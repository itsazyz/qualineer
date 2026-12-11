"""Optional AI assistance (Claude). AI never computes statistics: it restates the problem, proposes a tool,
maps columns / extracts literally-present values, and words the interpretation of engine output.

Every response is structured JSON, is re-validated here, and is rejected when it is not grounded in the input.
If AI is disabled or fails, callers fall back to the classic rule-based flow.
"""
from __future__ import annotations

import json
import logging
import re
import time
from datetime import datetime, timezone
from typing import Any

from ..catalog import CATEGORIES, TOOLS
from ..config import PROMPTS_DIR, settings
from ..engine.registry import SPECS, status_of

log = logging.getLogger("qualineer.ai")

PROMPT_VERSIONS = {"understand": "understand-v1", "extract_map": "extract-map-v1", "interpret": "interpret-v1", "prepare": "prepare-v1"}
FALLBACK_BETA = "server-side-fallback-2026-07-01"
# Models that accept `fallbacks: "default"` (Claude Haiku 5.5 does not).
FALLBACK_MODELS = {"claude-opus-5-5", "claude-opus-5", "claude-fable-5-1", "claude-sonnet-5-5"}


class AIUnavailable(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def _l10n_schema() -> dict[str, Any]:
    return {"type": "object", "properties": {"en": {"type": "string"}, "ar": {"type": "string"}}, "required": ["en", "ar"], "additionalProperties": False}


SLUGS = [t.slug for t in TOOLS]

UNDERSTAND_SCHEMA = {
    "type": "object",
    "properties": {
        "restatement": _l10n_schema(),
        "problem_type": {"type": "string", "enum": list(CATEGORIES)},
        "recommended": {"type": "object", "properties": {"slug": {"type": "string", "enum": SLUGS}, "reason": _l10n_schema()},
                        "required": ["slug", "reason"], "additionalProperties": False},
        "alternatives": {"type": "array", "items": {"type": "object", "properties": {"slug": {"type": "string", "enum": SLUGS}, "reason": _l10n_schema()},
                                                     "required": ["slug", "reason"], "additionalProperties": False}},
        "questions": {"type": "array", "items": _l10n_schema()},
    },
    "required": ["restatement", "problem_type", "recommended", "alternatives", "questions"],
    "additionalProperties": False,
}

EXTRACT_SCHEMA = {
    "type": "object",
    "properties": {
        "mapping": {"type": "array", "items": {"type": "object", "properties": {"column": {"type": "string"}, "source_index": {"type": ["integer", "null"]}},
                                                "required": ["column", "source_index"], "additionalProperties": False}},
        "rows": {"type": "array", "items": {"type": "object", "properties": {"cells": {"type": "array", "items": {
            "type": "object", "properties": {"column": {"type": "string"}, "value": {"type": "string"}}, "required": ["column", "value"], "additionalProperties": False}}},
            "required": ["cells"], "additionalProperties": False}},
        "params": {"type": "array", "items": {"type": "object", "properties": {"key": {"type": "string"}, "value": {"type": "string"}},
                                               "required": ["key", "value"], "additionalProperties": False}},
        "notes": {"type": "array", "items": _l10n_schema()},
    },
    "required": ["mapping", "rows", "params", "notes"],
    "additionalProperties": False,
}

INTERPRET_SCHEMA = {
    "type": "object",
    "properties": {"headline": _l10n_schema(), "summary": _l10n_schema(), "next_steps": {"type": "array", "items": _l10n_schema()}},
    "required": ["headline", "summary", "next_steps"],
    "additionalProperties": False,
}


def _client():
    if not settings.ai_enabled:
        raise AIUnavailable("ai_disabled")
    import anthropic

    return anthropic.Anthropic(api_key=settings.anthropic_api_key, timeout=float(settings.ai_timeout_s), max_retries=1)


def _prompt(name: str) -> str:
    return (PROMPTS_DIR / f"{name}.md").read_text(encoding="utf-8")


def conforms(value: Any, schema: dict[str, Any]) -> bool:
    """Minimal JSON-schema check (type, enum, required, properties, items) for providers without enforced schemas."""
    types = schema.get("type")
    types = types if isinstance(types, list) else [types] if types else []
    checks = {"object": lambda v: isinstance(v, dict), "array": lambda v: isinstance(v, list), "string": lambda v: isinstance(v, str),
              "integer": lambda v: isinstance(v, int) and not isinstance(v, bool), "null": lambda v: v is None}
    if types and not any(checks[t](value) for t in types):
        return False
    if "enum" in schema and value not in schema["enum"]:
        return False
    if isinstance(value, dict):
        if any(k not in value for k in schema.get("required", [])):
            return False
        return all(conforms(value[k], s) for k, s in schema.get("properties", {}).items() if k in value)
    if isinstance(value, list) and "items" in schema:
        return all(conforms(v, schema["items"]) for v in value)
    return True


MISTRAL_URL = "https://api.mistral.ai/v1/chat/completions"


def _call_mistral(name: str, payload: dict[str, Any], schema: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    import httpx

    system = _prompt(name)
    user = json.dumps(payload, ensure_ascii=False)
    headers = {"Authorization": f"Bearer {settings.mistral_api_key}", "Content-Type": "application/json", "Accept": "application/json"}
    formats = [
        {"type": "json_schema", "json_schema": {"name": name, "schema": schema, "strict": True}},
        {"type": "json_object"},  # older models: plain JSON mode, schema given in the prompt
    ]
    body: dict[str, Any] | None = None
    for i, fmt in enumerate(formats):
        sys_text = system if i == 0 else f"{system}\n\nReply with one JSON object that matches this JSON schema exactly:\n{json.dumps(schema)}"
        request = {"model": settings.mistral_model, "temperature": 0.2, "max_tokens": 6000, "response_format": fmt,
                   "messages": [{"role": "system", "content": sys_text}, {"role": "user", "content": user}]}
        res = None
        for attempt in range(3):  # Mistral's free tier allows very few requests per second: wait and retry on 429
            try:
                res = httpx.post(MISTRAL_URL, headers=headers, json=request, timeout=float(settings.ai_timeout_s))
            except httpx.TimeoutException:
                raise AIUnavailable("ai_timeout")
            except httpx.HTTPError:
                raise AIUnavailable("ai_unreachable")
            if res.status_code != 429:
                break
            log.warning("Mistral 429 (attempt %s): %s", attempt + 1, res.text[:300])
            try:
                wait = float(res.headers.get("retry-after", "") or 0)
            except (AttributeError, ValueError):
                wait = 0.0
            time.sleep(min(max(wait, 1.5 * (attempt + 1)), 6.0))
        if res.status_code in (400, 422) and i == 0:
            log.info("Mistral rejected json_schema format (%s); retrying with JSON mode", res.status_code)
            continue
        if res.status_code == 401 or res.status_code == 403:
            log.error("Mistral authentication failed")
            raise AIUnavailable("ai_auth")
        if res.status_code == 429:
            raise AIUnavailable("ai_rate_limited")
        if res.status_code >= 400:
            log.warning("Mistral request failed: %s %s", res.status_code, res.text[:300])
            raise AIUnavailable("ai_error")
        body = res.json()
        break
    if body is None:
        raise AIUnavailable("ai_error")
    choice = (body.get("choices") or [{}])[0]
    if choice.get("finish_reason") == "length":
        raise AIUnavailable("ai_incomplete")
    content = (choice.get("message") or {}).get("content") or ""
    if isinstance(content, list):  # some models return content chunks
        content = "".join(c.get("text", "") for c in content if isinstance(c, dict))
    try:
        data = json.loads(content)
    except json.JSONDecodeError:
        raise AIUnavailable("ai_bad_output")
    if not conforms(data, schema):
        log.warning("Mistral reply did not match the %s schema", name)
        raise AIUnavailable("ai_bad_output")
    provenance = {"source": "ai", "provider": "mistral", "model": body.get("model", settings.mistral_model), "prompt": PROMPT_VERSIONS[name],
                  "request_id": body.get("id"), "at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")}
    return data, provenance


def _call(name: str, payload: dict[str, Any], schema: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    if not settings.ai_enabled:
        raise AIUnavailable("ai_disabled")
    if settings.ai_provider == "mistral":
        return _call_mistral(name, payload, schema)
    import anthropic

    client = _client()
    request: dict[str, Any] = {
        "model": settings.anthropic_model,
        "max_tokens": 8000,
        "system": _prompt(name),
        "messages": [{"role": "user", "content": json.dumps(payload, ensure_ascii=False)}],
        "output_config": {"effort": "medium", "format": {"type": "json_schema", "schema": schema}},
    }
    try:
        if settings.anthropic_model in FALLBACK_MODELS:
            # server-side fallback on refusals; Haiku models do not support it, so it is only sent where it exists
            response = client.beta.messages.create(**request, betas=[FALLBACK_BETA], fallbacks="default")
        else:
            response = client.messages.create(**request)
    except anthropic.AuthenticationError:
        log.error("AI authentication failed")
        raise AIUnavailable("ai_auth")
    except anthropic.RateLimitError:
        raise AIUnavailable("ai_rate_limited")
    except anthropic.APITimeoutError:
        raise AIUnavailable("ai_timeout")
    except anthropic.APIStatusError as exc:
        log.warning("AI request failed: %s %s", exc.status_code, getattr(exc, "request_id", ""))
        raise AIUnavailable("ai_error")
    except anthropic.APIConnectionError:
        raise AIUnavailable("ai_unreachable")
    if response.stop_reason == "refusal":
        raise AIUnavailable("ai_declined")
    if response.stop_reason == "max_tokens":
        raise AIUnavailable("ai_incomplete")
    text = next((b.text for b in response.content if b.type == "text"), "")
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        raise AIUnavailable("ai_bad_output")
    provenance = {"source": "ai", "provider": "anthropic", "model": response.model, "prompt": PROMPT_VERSIONS[name], "request_id": getattr(response, "_request_id", None),
                  "at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")}
    return data, provenance


def understand(description: str, context: dict[str, Any] | None, table_preview: dict[str, Any] | None = None) -> dict[str, Any]:
    catalog = [{"slug": t.slug, "name": t.name["en"], "category": t.category, "when_to_use": t.when_to_use["en"], "status": status_of(t.slug)} for t in TOOLS]
    data, prov = _call("understand", {"description": description, "context": context or {}, "catalog": catalog}, UNDERSTAND_SCHEMA)
    rec = data["recommended"]
    alts = [a for a in data["alternatives"] if a["slug"] != rec["slug"]][:4]
    result: dict[str, Any] = {"restatement": data["restatement"], "problem_type": data["problem_type"], "recommended": rec,
                              "alternatives": alts, "questions": data["questions"][:3], "provenance": [prov]}
    if rec["slug"] in SPECS:
        result["extraction"] = extract_map(rec["slug"], description, table_preview)
        result["provenance"].append(result["extraction"].pop("provenance"))
    return result


_NUM = re.compile(r"-?\d+(?:[.,]\d+)*")


def _numbers(text: str) -> set[str]:
    return {n.replace(",", "") for n in _NUM.findall(text.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")))}


def extract_map(slug: str, description: str, table_preview: dict[str, Any] | None) -> dict[str, Any]:
    spec = SPECS[slug]
    tool = {"slug": slug, "columns": [c.to_schema() for c in spec.columns], "params": [p.to_schema() for p in spec.params]}
    payload: dict[str, Any] = {"tool": tool, "description": description}
    if table_preview:
        payload["table"] = {"headers": table_preview.get("headers", []), "rows": table_preview.get("rows", [])[:15]}
    data, prov = _call("extract_map", payload, EXTRACT_SCHEMA)
    col_keys = {c.key for c in spec.columns}
    param_keys = {p.key for p in spec.params}
    width = len(payload.get("table", {}).get("headers", []))
    mapping = {m["column"]: m["source_index"] for m in data["mapping"]
               if m["column"] in col_keys and (m["source_index"] is None or 0 <= m["source_index"] < width)}
    # Grounding: every extracted value must literally appear in the description.
    desc_cf = description.casefold()
    desc_nums = _numbers(description)
    rows, dropped = [], 0
    for r in data["rows"]:
        row = {}
        ok = True
        for c in r["cells"]:
            if c["column"] not in col_keys:
                continue
            v = c["value"].strip()
            grounded = v.casefold() in desc_cf or (_numbers(v) and _numbers(v) <= desc_nums)
            if not grounded:
                ok = False
                break
            row[c["column"]] = v
        if ok and row:
            rows.append(row)
        else:
            dropped += 1
    params = {p["key"]: p["value"] for p in data["params"] if p["key"] in param_keys and p["value"].strip()
              and (p["value"].casefold() in desc_cf or (_numbers(p["value"]) and _numbers(p["value"]) <= desc_nums))}
    notes = data["notes"][:5]
    if dropped:
        notes.append({"en": f"{dropped} suggested row(s) were discarded because their values are not in your description.",
                      "ar": f"تم استبعاد {dropped} صف مقترح لأن قيمه غير موجودة في وصفك."})
    return {"mapping": mapping, "rows": rows, "params": params, "notes": notes, "provenance": prov}


def _result_numbers(output: dict[str, Any]) -> set[str]:
    """All number spellings present in the engine output, in common display forms."""
    found: set[str] = set()

    def add(v: Any):
        if isinstance(v, bool):
            return
        if isinstance(v, (int, float)):
            f = float(v)
            for s in (str(v), f"{f:g}", f"{f:.0f}", f"{f:.1f}", f"{f:.2f}", f"{f:.3f}", f"{f:.4f}"):
                found.add(s.rstrip("0").rstrip(".") if "." in s else s)
                found.add(s)
        elif isinstance(v, str):
            found.update(_numbers(v))
        elif isinstance(v, dict):
            for x in v.values():
                add(x)
        elif isinstance(v, list):
            for x in v:
                add(x)

    add([output.get("metrics"), output.get("tables"), output.get("insights")])
    return {n.replace(",", "") for n in found}


def interpret(tool_name: dict[str, str], description: str | None, output: dict[str, Any]) -> dict[str, Any]:
    if output.get("status") != "success":
        raise AIUnavailable("result_not_interpretable")
    tables = [{"title": t["title"]["en"], "columns": [c["key"] for c in t["columns"]], "rows": t["rows"][:40]} for t in output["tables"][:2]]
    payload = {"tool": tool_name["en"], "description": description or "", "metrics": [{"label": m["label"]["en"], "value": m["value"], "display": m["display"]}
               for m in output["metrics"]], "tables": tables, "insights": [i["text"]["en"] for i in output["insights"]]}
    data, prov = _call("interpret", payload, INTERPRET_SCHEMA)
    allowed = _result_numbers(output) | _numbers(description or "") | {str(i) for i in range(0, 11)}
    texts = [data["headline"]["en"], data["headline"]["ar"], data["summary"]["en"], data["summary"]["ar"]] + [s[k] for s in data["next_steps"] for k in ("en", "ar")]
    ungrounded = sorted({n for t in texts for n in _numbers(t)} - allowed)
    if ungrounded:
        log.warning("AI interpretation rejected; ungrounded numbers %s", ungrounded[:10])
        raise AIUnavailable("ai_ungrounded")
    return {"headline": data["headline"], "summary": data["summary"], "next_steps": data["next_steps"][:4], "grounded": True, "provenance": prov}


# --------------------------------------------------------------------------- data preparation (reads the uploaded file)

_PAIR = {"type": "object", "properties": {"column": {"type": "string"}, "source_index": {"type": ["integer", "null"]}},
         "required": ["column", "source_index"], "additionalProperties": False}

PREPARE_SCHEMA = {
    "type": "object",
    "properties": {
        "file_summary": _l10n_schema(),
        "sheet": {"type": ["string", "null"]},
        "op": {"type": "string", "enum": ["direct", "aggregate", "unpivot"]},
        "columns": {"type": "array", "items": _PAIR},
        "filters": {"type": "array", "items": {"type": "object", "properties": {
            "source_index": {"type": "integer"}, "op": {"type": "string", "enum": ["equals", "not_equals"]},
            "values": {"type": "array", "items": {"type": "string"}}}, "required": ["source_index", "op", "values"], "additionalProperties": False}},
        "measure": {"type": "object", "properties": {
            "column": {"type": "string"}, "agg": {"type": "string", "enum": ["none", "count", "sum", "mean", "min", "max"]},
            "source_index": {"type": ["integer", "null"]}}, "required": ["column", "agg", "source_index"], "additionalProperties": False},
        "value_columns": {"type": "array", "items": {"type": "integer"}},
        "value_column": {"type": "string"},
        "name_column": {"type": "string"},
        "params": {"type": "array", "items": {"type": "object", "properties": {"key": {"type": "string"}, "value": {"type": "string"}},
                                               "required": ["key", "value"], "additionalProperties": False}},
        "warnings": {"type": "array", "items": _l10n_schema()},
        "confidence": {"type": "string", "enum": ["high", "medium", "low"]},
    },
    "required": ["file_summary", "sheet", "op", "columns", "filters", "measure", "value_columns", "value_column", "name_column",
                 "params", "warnings", "confidence"],
    "additionalProperties": False,
}


def prepare(slug: str, tables: list[Any], active: Any, *, filename: str, description: str = "", note: str = "") -> dict[str, Any]:
    """Reads the uploaded file, plans how it becomes this tool's input, executes the plan and checks the result.

    One self-correction round: when the planned data fails the tool's own checks, the problems are sent back once.
    """
    from ..catalog import BY_SLUG
    from ..engine.base import coerce_rows, coerce_value
    from .prepare import apply_plan, check_plan, describe_plan, normalise_plan, table_payload

    spec = SPECS[slug]
    info = BY_SLUG[slug]
    tool = {"slug": slug, "name": info.name["en"], "purpose": info.description["en"], "when_to_use": info.when_to_use["en"],
            "data_requirements": info.data_requirements["en"], "columns": [c.to_schema() for c in spec.columns],
            "params": [p.to_schema() for p in spec.params], "min_rows": spec.min_rows, "example_rows": spec.example_rows[:4]}
    payload: dict[str, Any] = {
        "tool": tool,
        "goal": (description or "")[:3000],
        "instruction": (note or "")[:500],
        "file": {"filename": filename, "active_sheet": active.sheet, "sheets": [table_payload(t) for t in tables],
                 "notes": [n[:200] for n in (active.notes or [])[:30]]},
    }
    by_sheet = {t.sheet: t for t in tables}
    started = time.monotonic()
    provenance: list[dict[str, Any]] = []
    data: dict[str, Any] = {}
    table = active
    plan: dict[str, Any] = {}
    plan_notes: list[dict[str, str]] = []
    rows: list[dict[str, str]] = []
    problems: list[dict[str, Any]] = []
    plan_errors: list[dict[str, Any]] = []
    for attempt in range(2):
        data, prov = _call("prepare", payload, PREPARE_SCHEMA)
        provenance.append(prov)
        table = by_sheet.get(data.get("sheet")) or active
        plan, plan_errors, plan_notes = check_plan(spec, table, normalise_plan(data))
        rows, coerce_errors = [], []
        if not plan_errors:
            rows = apply_plan(spec, table, plan, settings.max_rows)
            _clean, coerce_errors = coerce_rows(spec, rows, table.decimal_comma)
        problems = plan_errors + coerce_errors[:12]
        if not problems or attempt == 1 or time.monotonic() - started > 22:
            break
        payload["previous_attempt"] = {
            "your_reply": data,
            "problems": [e["message"]["en"] + (f" (prepared row {e['row']})" if e.get("row") else "") for e in problems[:12]],
        }

    # Parameters: choices must be valid options; numbers and text must literally appear in the goal, the note or the file.
    corpus = " ".join([description or "", note or "", " ".join(active.notes or []), " ".join(table.headers),
                       " ".join(" ".join(r) for r in table.rows[:300])])
    corpus_cf, corpus_nums = corpus.casefold(), _numbers(corpus)
    params: dict[str, str] = {}
    for p in data.get("params", []):
        field = next((f for f in spec.params if f.key == p["key"]), None)
        value = p["value"].strip()
        if not field or not value:
            continue
        if field.type == "select":
            ok = coerce_value(field, value)[1] is None
        else:
            ok = value.casefold() in corpus_cf or bool(_numbers(value) and _numbers(value) <= corpus_nums)
        if ok:
            params[field.key] = value

    return {
        "ok": not problems,
        "file_summary": data.get("file_summary") or {"en": "", "ar": ""},
        "sheet": table.sheet,
        "plan": plan,
        "steps": [] if plan_errors else describe_plan(spec, table, plan, len(rows)),
        "warnings": (data.get("warnings") or [])[:5] + plan_notes,
        "confidence": data.get("confidence", "medium"),
        "params": params,
        "rows": rows[:30],
        "row_count": len(rows),
        "source_rows": len(table.rows),
        "errors": problems[:20],
        "attempts": len(provenance),
        "provenance": provenance,
    }
