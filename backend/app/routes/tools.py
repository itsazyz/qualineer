"""Tool catalog, templates, upload parsing, validation and execution."""
from __future__ import annotations

import csv
import hashlib
import io
import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..engine.base import coerce_params, coerce_rows
from ..engine.registry import SPECS, all_records, tool_record
from ..catalog import BY_SLUG
from ..models import Case, ToolResult
from ..schemas import ParseRequest, PrepareRequest, RunRequest, result_out
from ..security import new_public_id, owns, require_device
from ..services import ai, runner
from ..services.mapping import check_mapping, profile_table, suggest_mapping

router = APIRouter(prefix="/api", tags=["tools"])

LIST_FIELDS = ("number", "slug", "category", "category_label", "name", "description", "when_to_use", "status", "engine_kind")


def _tool_or_404(slug: str) -> dict[str, Any]:
    if slug not in BY_SLUG:
        raise HTTPException(404, {"code": "tool_not_found"})
    return tool_record(slug)


@router.get("/tools")
def list_tools(category: str | None = None, status: str | None = None) -> dict[str, Any]:
    items = [{k: t[k] for k in LIST_FIELDS} for t in all_records()]
    if category:
        items = [t for t in items if t["category"] == category]
    if status:
        items = [t for t in items if t["status"] == status]
    return {"items": items, "count": len(items)}


@router.get("/tools/{slug}")
def get_tool(slug: str) -> dict[str, Any]:
    return _tool_or_404(slug)


@router.get("/tools/{slug}/template")
def template(slug: str, format: str = Query("csv", pattern="^(csv|xlsx)$"), lang: str = Query("en", pattern="^(en|ar)$")) -> Response:
    _tool_or_404(slug)
    spec = SPECS.get(slug)
    if not spec or not spec.columns:
        raise HTTPException(404, {"code": "no_template"})
    header = [c.label[lang] for c in spec.columns]
    rows = [[_example_cell(r.get(c.key)) for c in spec.columns] for r in spec.example_rows]
    name = f"qualineer_{slug}_template.{format}"
    if format == "csv":
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\r\n")
        w.writerow(header)
        w.writerows(rows)
        body, mime = ("﻿" + buf.getvalue()).encode("utf-8"), "text/csv; charset=utf-8"
    else:
        from openpyxl import Workbook

        wb = Workbook()
        ws = wb.active
        ws.title = "data"
        ws.sheet_view.rightToLeft = lang == "ar"
        ws.append(header)
        for r, src in zip(rows, spec.example_rows):
            ws.append([src.get(c.key) if isinstance(src.get(c.key), (int, float)) else v for v, c in zip(r, spec.columns)])
        out = io.BytesIO()
        wb.save(out)
        body, mime = out.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    return Response(body, media_type=mime, headers={"Content-Disposition": f'attachment; filename="{name}"',
                                                    "X-Content-SHA256": hashlib.sha256(body).hexdigest()})


def _example_cell(v: Any) -> str:
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


@router.post("/parse")
def parse_generic(body: ParseRequest) -> dict[str, Any]:
    """Reads any supported file before a tool is chosen; returns a preview and a profile of its columns."""
    try:
        table, data, filename = runner.load_upload("", body.upload.model_dump(), body.has_header, body.sheet)
    except runner.SourceError as exc:
        return {"ok": False, "errors": exc.errors}
    profile = {"filename": filename, **profile_table(table)}
    # every analysable worksheet, so a recommendation can come from whichever sheet fits a tool
    sheet_profiles = []
    for s in table.sheets:
        if s["kind"] in ("data", "text"):
            other = table if s["name"] == table.sheet else runner.load_upload("", body.upload.model_dump(), body.has_header, s["name"])[0]
            p = profile_table(other)
            sheet_profiles.append({"sheet": s["name"], "headers": p["headers"], "columns": p["columns"], "row_count": p["row_count"]})
    profile["sheet_profiles"] = sheet_profiles[:20]
    return {"ok": True, "filename": filename, "size": len(data), "table": table.to_dict(preview_rows=25), "profile": profile, "errors": []}


@router.post("/parse/{slug}")
def parse(slug: str, body: ParseRequest) -> dict[str, Any]:
    _tool_or_404(slug)
    if slug not in SPECS:
        raise HTTPException(400, {"code": "guidance_only"})
    try:
        table, data, filename = runner.load_upload(slug, body.upload.model_dump(), body.has_header, body.sheet)
    except runner.SourceError as exc:
        return {"ok": False, "errors": exc.errors}
    mapping = suggest_mapping(SPECS[slug], table)
    return {"ok": True, "filename": filename, "size": len(data), "table": table.to_dict(preview_rows=25), "mapping": mapping,
            "column_errors": check_mapping(SPECS[slug], table, mapping), "errors": []}


@router.post("/ai/prepare/{slug}")
def ai_prepare(slug: str, body: PrepareRequest) -> dict[str, Any]:
    """The assistant reads the uploaded file (every data sheet) and prepares it as this tool's input."""
    _tool_or_404(slug)
    if slug not in SPECS or not SPECS[slug].columns:
        raise HTTPException(400, {"code": "guidance_only"})
    upload = body.upload.model_dump()
    try:
        active, _data, filename = runner.load_upload(slug, upload, body.has_header, body.sheet)
    except runner.SourceError as exc:
        return {"ok": False, "code": "unreadable", "errors": exc.errors}
    tables = [active]
    for s in active.sheets:
        if len(tables) >= 6:
            break
        if s.get("kind") in ("data", "text") and s["name"] != active.sheet:
            try:
                tables.append(runner.load_upload(slug, upload, body.has_header, s["name"])[0])
            except runner.SourceError:
                continue
    try:
        res = ai.prepare(slug, tables, active, filename=filename, description=body.description or "", note=body.note or "")
    except ai.AIUnavailable as exc:
        return {"ok": False, "code": exc.code, "errors": []}
    res["code"] = None if res["ok"] else "not_ready"
    return res


@router.post("/tools/{slug}/validate")
def validate(slug: str, body: RunRequest) -> dict[str, Any]:
    _tool_or_404(slug)
    spec = SPECS.get(slug)
    if spec is None:
        raise HTTPException(400, {"code": "guidance_only"})
    try:
        rows, _raw, parsed, decimal_comma, warnings = runner.resolve_source(slug, body.source.model_dump())
    except runner.SourceError as exc:
        return {"ok": False, "rows": [], "errors": exc.errors, "warnings": []}
    column_errors = parsed.get("column_errors") or []
    clean, errors = ([], []) if column_errors else coerce_rows(spec, rows, decimal_comma)
    _p, perrs = coerce_params(spec, body.params)
    errors = column_errors + errors + perrs
    return {"ok": not errors, "rows": [{k: v for k, v in r.items()} for r in clean[:200]], "row_count": len(clean), "errors": errors[:200],
            "warnings": warnings, "mapping": parsed.get("mapping"), "table": (parsed.get("table") or {}) | {"rows": (parsed.get("table") or {}).get("rows", [])[:25]}}


@router.post("/tools/{slug}/run")
def run(slug: str, body: RunRequest, owner: str = Depends(require_device), db: Session = Depends(get_db)) -> dict[str, Any]:
    _tool_or_404(slug)
    case = None
    if body.case_id:
        case = db.scalar(select(Case).where(Case.public_id == body.case_id))
        if case is None or not owns(owner, case.owner_hash):
            raise HTTPException(404, {"code": "case_not_found"})
    raw = None
    try:
        rows, raw, parsed, decimal_comma, warnings = runner.resolve_source(slug, body.source.model_dump())
        output = runner.run_rows(slug, rows, body.params, decimal_comma=decimal_comma, warnings=warnings,
                                 column_errors=parsed.get("column_errors"))
    except runner.SourceError as exc:
        parsed, output = {"kind": body.source.kind}, runner.failed(exc.errors)
    parsed["params"] = body.params
    canonical = json.dumps(output, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str)
    result = ToolResult(public_id=new_public_id(), owner_hash=owner, case_id=case.id if case else None, tool_slug=slug, status=output["status"],
                        input_raw=raw, input_parsed=parsed, output=output, provenance={"source": "manual", "engine": "qualineer"},
                        engine_version=output.get("engine_version") or "guidance", checksum=hashlib.sha256(canonical.encode()).hexdigest())
    db.add(result)
    if case is not None:
        case.selected_tool_slug = slug
    db.commit()
    db.refresh(result)
    return result_out(result)
