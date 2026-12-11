"""Turns a run request (manual rows, example or uploaded file) into validated engine output."""
from __future__ import annotations

import base64
import binascii
import logging
import math
from pathlib import Path
from typing import Any

import numpy as np

from ..catalog import BY_SLUG
from ..config import settings
from ..engine.base import ValidationFailed, coerce_params, coerce_rows, err
from ..engine.registry import SPECS
from .mapping import apply_mapping, check_mapping, sheet_scorer, suggest_mapping
from .parser import ParseError, ParsedTable, parse_upload
from .prepare import apply_plan, check_plan, normalise_plan

log = logging.getLogger("qualineer.runner")


class SourceError(Exception):
    def __init__(self, errors: list[dict[str, Any]]):
        super().__init__("source error")
        self.errors = errors


def _clean_json(obj: Any) -> Any:
    """Converts numpy scalars and rejects non-finite numbers anywhere in the output."""
    if isinstance(obj, dict):
        return {str(k): _clean_json(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_clean_json(v) for v in obj]
    if isinstance(obj, np.generic):
        obj = obj.item()
    if isinstance(obj, np.ndarray):
        return [_clean_json(v) for v in obj.tolist()]
    if isinstance(obj, float) and not math.isfinite(obj):
        return None
    return obj


def failed(errors: list[dict[str, Any]], warnings: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    return {"status": "failed_validation", "summary": {}, "metrics": [], "tables": [], "charts": [], "insights": [],
            "warnings": warnings or [], "errors": errors}


def guidance(slug: str) -> dict[str, Any]:
    info = BY_SLUG[slug]
    return {"status": "guidance_only", "summary": {}, "metrics": [], "tables": [], "charts": [], "insights": [], "warnings": [],
            "errors": [], "guidance": {"steps": info.guidance, "when_to_use": info.when_to_use, "data_requirements": info.data_requirements}}


def run_rows(slug: str, rows: list[dict[str, Any]], params: dict[str, Any] | None, *, decimal_comma: bool = False,
             warnings: list[dict[str, Any]] | None = None, column_errors: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    if slug not in SPECS:
        return guidance(slug)
    spec = SPECS[slug]
    if column_errors:
        # one clear message per column beats one error per text row
        return failed(column_errors, warnings)
    if len(rows) > settings.max_rows:
        return failed([err("too_many_rows", f"Too many rows ({len(rows)}); the limit is {settings.max_rows}.",
                           f"عدد الصفوف كبير جدًا ({len(rows)})؛ الحد الأقصى {settings.max_rows}.")], warnings)
    clean, errors = coerce_rows(spec, rows, decimal_comma)
    prm, perrs = coerce_params(spec, params or {})
    errors += perrs
    if errors:
        return failed(errors[:200], warnings)
    try:
        out = spec.run(clean, prm, {}).to_dict()
    except ValidationFailed as exc:
        return failed(exc.errors, warnings)
    except (ArithmeticError, ValueError, FloatingPointError) as exc:
        log.warning("engine %s could not compute: %s", slug, exc)
        return failed([err("cannot_compute", "These values cannot be analysed with this tool. Check the data for extreme or inconsistent values.",
                           "لا يمكن تحليل هذه القيم بهذه الأداة. تحقّق من وجود قيم متطرفة أو غير متسقة في البيانات.")], warnings)
    out["warnings"] = (warnings or []) + out["warnings"]
    out["engine_version"] = spec.version
    return _clean_json(out)


def load_upload(slug: str, upload: dict[str, Any], has_header: bool | None = None, sheet: str | None = None) -> tuple[ParsedTable, bytes, str]:
    filename = str(upload.get("filename") or "data.csv")[:200]
    ext = Path(filename).suffix.lower()
    if ext not in settings.allowed_upload_ext:
        raise SourceError([err("file_type", f"Files of type {ext or '(none)'} are not accepted. Use CSV, TSV, TXT, XLSX or JSON.",
                               f"لا تُقبل الملفات من النوع {ext or '(بدون امتداد)'}. استخدم CSV أو TSV أو TXT أو XLSX أو JSON.")])
    try:
        data = base64.b64decode(upload.get("content_b64") or "", validate=True)
    except (binascii.Error, ValueError):
        raise SourceError([err("bad_upload", "The uploaded file could not be read.", "تعذّرت قراءة الملف المرفوع.")])
    if len(data) > settings.max_upload_bytes:
        raise SourceError([err("file_too_large", f"The file is larger than {settings.max_upload_bytes // (1024 * 1024)} MB.",
                               f"حجم الملف أكبر من {settings.max_upload_bytes // (1024 * 1024)} ميغابايت.")])
    spec = SPECS.get(slug)
    hints = set().union(*(c.match_words() for c in spec.columns)) if spec and spec.columns else None
    try:
        table = parse_upload(filename, data, has_header=has_header, hint_words=hints, sheet=sheet or None,
                             scorer=sheet_scorer(spec) if spec and spec.columns else None)
    except ParseError as exc:
        raise SourceError([{"code": exc.code, "message": exc.message}])
    return table, data, filename


def resolve_source(slug: str, source: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, Any] | None, dict[str, Any], bool, list[dict[str, Any]]]:
    """Returns (rows, raw_record, parsed_record, decimal_comma, warnings)."""
    spec = SPECS.get(slug)
    kind = source.get("kind") or "manual"
    if spec is None:
        return [], None, {"kind": kind}, False, []
    if kind == "example":
        return list(spec.example_rows), None, {"kind": "example", "rows": spec.example_rows}, False, []
    if kind == "upload":
        table, data, filename = load_upload(slug, source.get("upload") or {}, source.get("has_header"), source.get("sheet"))
        raw = {"filename": filename, "size": len(data), "format": table.format, "encoding": table.encoding,
               "content_b64": base64.b64encode(data).decode()}
        if isinstance(source.get("transform"), dict):
            # A preparation plan (usually proposed by the assistant): re-checked and executed here on every run.
            plan, column_errors, _notes = check_plan(spec, table, normalise_plan(source["transform"]))
            rows = [] if column_errors else apply_plan(spec, table, plan, settings.max_rows + 1)
            parsed = {"kind": "upload", "table": table.to_dict(), "mapping": None, "transform": plan, "rows": rows, "column_errors": column_errors}
            return rows, raw, parsed, table.decimal_comma, table.warnings
        mapping = source.get("mapping") or suggest_mapping(spec, table)
        rows = apply_mapping(spec, table, mapping)
        column_errors = check_mapping(spec, table, mapping)
        parsed = {"kind": "upload", "table": table.to_dict(), "mapping": mapping, "rows": rows, "column_errors": column_errors}
        return rows, raw, parsed, table.decimal_comma, table.warnings
    rows = source.get("rows") or []
    if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
        raise SourceError([err("bad_rows", "Rows must be a list of records.", "يجب أن تكون الصفوف قائمة سجلات.")])
    return rows, None, {"kind": "manual", "rows": rows}, False, []
