"""Request bodies and response serialisers."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, Field

from .models import Case, ToolResult

Lang = Literal["en", "ar"]


class Upload(BaseModel):
    filename: str = Field(max_length=200)
    content_b64: str


class Source(BaseModel):
    kind: Literal["manual", "upload", "example"] = "manual"
    rows: list[dict[str, Any]] | None = None
    upload: Upload | None = None
    mapping: dict[str, int | None] | None = None
    has_header: bool | None = None
    sheet: str | None = Field(default=None, max_length=120)
    transform: dict[str, Any] | None = None  # data-preparation plan (see services/prepare.py)


class RunRequest(BaseModel):
    source: Source
    params: dict[str, Any] = Field(default_factory=dict)
    case_id: str | None = Field(default=None, max_length=32)
    interpretation_lang: Lang | None = None


class ParseRequest(BaseModel):
    upload: Upload
    has_header: bool | None = None
    sheet: str | None = Field(default=None, max_length=120)


class PrepareRequest(BaseModel):
    upload: Upload
    has_header: bool | None = None
    sheet: str | None = Field(default=None, max_length=120)
    description: str | None = Field(default=None, max_length=5000)
    note: str | None = Field(default=None, max_length=500)


class CaseContext(BaseModel):
    process: str | None = Field(default=None, max_length=300)
    product: str | None = Field(default=None, max_length=300)
    goal: str | None = Field(default=None, max_length=40)
    data_type: str | None = Field(default=None, max_length=40)
    urgency: str | None = Field(default=None, max_length=20)
    goal_text: str | None = Field(default=None, max_length=500)


class DataProfile(BaseModel):
    filename: str | None = Field(default=None, max_length=200)
    headers: list[str] = Field(default_factory=list, max_length=60)
    columns: list[dict[str, Any]] = Field(default_factory=list, max_length=60)
    row_count: int = 0
    has_header: bool = True
    rows: list[list[str]] = Field(default_factory=list, max_length=15)
    sheet: str | None = Field(default=None, max_length=120)
    sheets: list[dict[str, Any]] = Field(default_factory=list, max_length=60)
    notes: list[str] = Field(default_factory=list, max_length=60)
    sheet_profiles: list[dict[str, Any]] = Field(default_factory=list, max_length=20)


class CaseCreate(BaseModel):
    problem_description: str = Field(min_length=3, max_length=5000)
    data_profile: DataProfile | None = None
    title: str | None = Field(default=None, max_length=200)
    context: CaseContext = Field(default_factory=CaseContext)
    language: Lang = "en"
    entry_path: Literal["guided", "direct"] = "guided"
    selected_tool_slug: str | None = Field(default=None, max_length=80)


class CaseUpdate(BaseModel):
    problem_description: str | None = Field(default=None, min_length=3, max_length=5000)
    data_profile: DataProfile | None = None
    title: str | None = Field(default=None, max_length=200)
    context: CaseContext | None = None
    selected_tool_slug: str | None = Field(default=None, max_length=80)
    status: Literal["open", "closed"] | None = None
    ai_understanding_confirmed: bool | None = None


class ClassifyRequest(BaseModel):
    problem_description: str = Field(min_length=3, max_length=5000)
    context: CaseContext = Field(default_factory=CaseContext)
    data_profile: DataProfile | None = None


class AttachRequest(BaseModel):
    case_id: str | None = Field(default=None, max_length=32)
    title: str | None = Field(default=None, max_length=200)
    problem_description: str | None = Field(default=None, max_length=5000)
    language: Lang = "en"


class UnderstandRequest(BaseModel):
    case_id: str = Field(max_length=32)
    table_preview: dict[str, Any] | None = None


def iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def case_out(c: Case, *, full: bool = True) -> dict[str, Any]:
    d: dict[str, Any] = {
        "id": c.public_id,
        "title": c.title,
        "problem_description": c.problem_description,
        "language": c.language,
        "entry_path": c.entry_path,
        "detected_category": c.detected_category,
        "selected_tool_slug": c.selected_tool_slug,
        "status": c.status,
        "created_at": iso(c.created_at),
        "updated_at": iso(c.updated_at),
        "result_count": len(c.results),
    }
    if full:
        d["context"] = c.context or {}
        d["recommendation"] = c.recommendation
        d["ai_understanding"] = c.ai_understanding
        d["tools"] = [{"slug": t.tool_slug, "rank": t.rank, "score": t.score, "reason": t.reason, "selected": t.selected} for t in c.tools]
        d["results"] = [result_summary(r) for r in c.results]
    return d


def result_summary(r: ToolResult) -> dict[str, Any]:
    return {"id": r.public_id, "tool_slug": r.tool_slug, "status": r.status, "created_at": iso(r.created_at),
            "headline": (r.output.get("insights") or [{}])[0].get("text") if r.output else None}


def result_out(r: ToolResult, include_raw: bool = False) -> dict[str, Any]:
    raw = None
    if r.input_raw:
        raw = {k: v for k, v in r.input_raw.items() if k != "content_b64"}
        if include_raw:
            raw["content_b64"] = r.input_raw.get("content_b64")
    return {
        "id": r.public_id,
        "tool_slug": r.tool_slug,
        "case_id": r.case.public_id if r.case else None,
        "status": r.status,
        "input_raw": raw,
        "input_parsed": r.input_parsed,
        "output": r.output,
        "interpretation": r.interpretation,
        "provenance": r.provenance,
        "engine_version": r.engine_version,
        "checksum": r.checksum,
        "created_at": iso(r.created_at),
    }
