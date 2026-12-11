"""Cases (owned by a device token), recommendations and results."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..catalog import BY_SLUG
from ..config import settings
from ..db import get_db
from ..engine.registry import tool_record
from ..models import Case, CaseTool, ToolResult
from ..schemas import AttachRequest, CaseCreate, CaseUpdate, ClassifyRequest, UnderstandRequest, case_out, result_out
from ..security import new_public_id, owns, require_device
from ..services import ai
from ..services.classifier import classify
from ..services.exporter import FORMATS, ExportError, Exporter
from ..services.text_data import describe

router = APIRouter(prefix="/api", tags=["cases"])


def _case(db: Session, public_id: str, owner: str) -> Case:
    case = db.scalar(select(Case).where(Case.public_id == public_id))
    if case is None or not owns(owner, case.owner_hash):
        raise HTTPException(404, {"code": "case_not_found"})
    return case


def _result(db: Session, public_id: str, owner: str) -> ToolResult:
    r = db.scalar(select(ToolResult).where(ToolResult.public_id == public_id))
    if r is None or not owns(owner, r.owner_hash):
        raise HTTPException(404, {"code": "result_not_found"})
    return r


def _title(text: str) -> str:
    first = text.strip().split("\n")[0]
    return first if len(first) <= 80 else first[:77].rstrip() + "…"


def _apply_recommendation(db: Session, case: Case) -> None:
    rec = classify(case.problem_description, case.context)
    # Data written in the description itself ("scratches 330, dents 260"); the web app loads it when no file is attached.
    rec["description_data"] = describe(case.problem_description)
    case.recommendation = rec
    case.detected_category = rec["category"]
    for t in list(case.tools):
        db.delete(t)
    case.tools = [CaseTool(tool_slug=r["slug"], rank=r["rank"], score=r["score"], reason=r["reason"], selected=r["slug"] == case.selected_tool_slug)
                  for r in [rec["top"], *rec["alternatives"]]]


@router.post("/classify")
def classify_only(body: ClassifyRequest) -> dict[str, Any]:
    ctx = body.context.model_dump()
    if body.data_profile:
        ctx["data_profile"] = body.data_profile.model_dump()
    return classify(body.problem_description, ctx)


@router.post("/cases", status_code=201)
def create_case(body: CaseCreate, owner: str = Depends(require_device), db: Session = Depends(get_db)) -> dict[str, Any]:
    if body.selected_tool_slug and body.selected_tool_slug not in BY_SLUG:
        raise HTTPException(400, {"code": "tool_not_found"})
    case = Case(public_id=new_public_id(), owner_hash=owner, title=(body.title or "").strip() or _title(body.problem_description),
                problem_description=body.problem_description.strip(),
                context={**body.context.model_dump(exclude_none=True), **({"data_profile": body.data_profile.model_dump()} if body.data_profile else {})},
                language=body.language,
                entry_path=body.entry_path, selected_tool_slug=body.selected_tool_slug)
    db.add(case)
    _apply_recommendation(db, case)
    db.commit()
    db.refresh(case)
    return case_out(case)


@router.get("/cases")
def list_cases(owner: str = Depends(require_device), db: Session = Depends(get_db), limit: int = Query(50, ge=1, le=200)) -> dict[str, Any]:
    cases = db.scalars(select(Case).where(Case.owner_hash == owner).order_by(Case.updated_at.desc()).limit(limit)).all()
    return {"items": [case_out(c, full=False) for c in cases]}


@router.get("/cases/{case_id}")
def get_case(case_id: str, owner: str = Depends(require_device), db: Session = Depends(get_db)) -> dict[str, Any]:
    return case_out(_case(db, case_id, owner))


@router.patch("/cases/{case_id}")
def update_case(case_id: str, body: CaseUpdate, owner: str = Depends(require_device), db: Session = Depends(get_db)) -> dict[str, Any]:
    case = _case(db, case_id, owner)
    reclassify = False
    if body.problem_description is not None and body.problem_description.strip() != case.problem_description:
        case.problem_description = body.problem_description.strip()
        reclassify = True
    if body.context is not None or body.data_profile is not None:
        profile = body.data_profile.model_dump() if body.data_profile else (case.context or {}).get("data_profile")
        base = body.context.model_dump(exclude_none=True) if body.context is not None else {k: v for k, v in (case.context or {}).items() if k != "data_profile"}
        case.context = {**base, **({"data_profile": profile} if profile else {})}
        reclassify = True
    if body.title is not None:
        case.title = body.title.strip() or _title(case.problem_description)
    if body.selected_tool_slug is not None:
        if body.selected_tool_slug not in BY_SLUG:
            raise HTTPException(400, {"code": "tool_not_found"})
        case.selected_tool_slug = body.selected_tool_slug
        for t in case.tools:
            t.selected = t.tool_slug == body.selected_tool_slug
    if body.status is not None:
        case.status = body.status
    if body.ai_understanding_confirmed is not None and case.ai_understanding:
        case.ai_understanding = {**case.ai_understanding, "confirmed": body.ai_understanding_confirmed}
    if reclassify:
        _apply_recommendation(db, case)
    db.commit()
    db.refresh(case)
    return case_out(case)


@router.delete("/cases/{case_id}", status_code=204)
def delete_case(case_id: str, owner: str = Depends(require_device), db: Session = Depends(get_db)) -> Response:
    case = _case(db, case_id, owner)
    for r in list(case.results):
        db.delete(r)
    db.delete(case)
    db.commit()
    return Response(status_code=204)


# --------------------------------------------------------------------------- results

@router.get("/results/{result_id}")
def get_result(result_id: str, owner: str = Depends(require_device), db: Session = Depends(get_db)) -> dict[str, Any]:
    return result_out(_result(db, result_id, owner))


@router.delete("/results/{result_id}", status_code=204)
def delete_result(result_id: str, owner: str = Depends(require_device), db: Session = Depends(get_db)) -> Response:
    db.delete(_result(db, result_id, owner))
    db.commit()
    return Response(status_code=204)


@router.post("/results/{result_id}/attach")
def attach_result(result_id: str, body: AttachRequest, owner: str = Depends(require_device), db: Session = Depends(get_db)) -> dict[str, Any]:
    """Saves a quick run into an existing case, or into a new case created from it."""
    r = _result(db, result_id, owner)
    if body.case_id:
        case = _case(db, body.case_id, owner)
    else:
        info = BY_SLUG[r.tool_slug]
        desc = (body.problem_description or "").strip() or f"{info.name[body.language]}"
        case = Case(public_id=new_public_id(), owner_hash=owner, title=(body.title or "").strip() or _title(desc), problem_description=desc,
                    context={}, language=body.language, entry_path="direct", selected_tool_slug=r.tool_slug)
        db.add(case)
        db.flush()
        _apply_recommendation(db, case)
    r.case_id = case.id
    case.selected_tool_slug = r.tool_slug
    db.commit()
    db.refresh(case)
    return case_out(case)


@router.get("/results/{result_id}/export")
def export_result(result_id: str, formats: str = Query("all", max_length=400), lang: str = Query("en", pattern="^(en|ar)$"),
                  owner: str = Depends(require_device), db: Session = Depends(get_db)) -> Response:
    r = _result(db, result_id, owner)
    record = {**result_out(r), "public_id": r.public_id, "created_at": r.created_at}
    case = {"public_id": r.case.public_id, "title": r.case.title, "problem_description": r.case.problem_description} if r.case else None
    try:
        exporter = Exporter(record, tool_record(r.tool_slug), case, lang)
        keys = exporter.available() if formats == "all" else [k.strip() for k in formats.split(",") if k.strip()]
        unknown = [k for k in keys if k not in FORMATS]
        if unknown or not keys:
            raise HTTPException(400, {"code": "unknown_format", "formats": unknown})
        artifact = exporter.build(keys[0]) if len(keys) == 1 else exporter.bundle(keys)
    except ExportError as exc:
        raise HTTPException(exc.status, {"code": exc.code})
    return Response(artifact.content, media_type=artifact.mime, headers={
        "Content-Disposition": f'attachment; filename="{artifact.filename}"', "X-Content-SHA256": artifact.sha256,
        "X-Filename": artifact.filename, "Access-Control-Expose-Headers": "Content-Disposition, X-Content-SHA256, X-Filename"})


# --------------------------------------------------------------------------- AI (optional)

@router.post("/ai/understand")
def ai_understand(body: UnderstandRequest, owner: str = Depends(require_device), db: Session = Depends(get_db)) -> dict[str, Any]:
    case = _case(db, body.case_id, owner)
    try:
        profile = (case.context or {}).get("data_profile")
        preview = body.table_preview or ({"headers": profile["headers"], "rows": profile["rows"]} if profile else None)
        context = {k: v for k, v in (case.context or {}).items() if k != "data_profile"}
        if profile and profile.get("notes"):
            context["file_notes"] = profile["notes"][:40]  # e.g. the workbook's Read Me sheet
        if profile and profile.get("sheet"):
            context["file_sheet"] = profile["sheet"]
        understanding = ai.understand(case.problem_description, context, preview)
    except ai.AIUnavailable as exc:
        return {"ok": False, "code": exc.code}
    case.ai_understanding = {**understanding, "confirmed": False}
    db.commit()
    return {"ok": True, "understanding": case.ai_understanding}


@router.post("/results/{result_id}/interpret")
def ai_interpret(result_id: str, owner: str = Depends(require_device), db: Session = Depends(get_db)) -> dict[str, Any]:
    r = _result(db, result_id, owner)
    if not settings.ai_enabled:
        return {"ok": False, "code": "ai_disabled"}
    try:
        interp = ai.interpret(BY_SLUG[r.tool_slug].name, r.case.problem_description if r.case else None, r.output)
    except ai.AIUnavailable as exc:
        return {"ok": False, "code": exc.code}
    r.interpretation = interp
    r.provenance = {**(r.provenance or {}), "interpretation": interp["provenance"]}
    db.commit()
    return {"ok": True, "interpretation": interp}
