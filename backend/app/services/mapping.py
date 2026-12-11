"""Column mapping between an uploaded table and a tool's input columns."""
from __future__ import annotations

from typing import Any

from ..engine.base import ToolSpec
from .parser import ParsedTable, looks_numeric, normalise_label, numeric_columns


def _numeric_share(table: ParsedTable, idx: int) -> float:
    values = [r[idx] for r in table.rows if idx < len(r) and r[idx].strip()]
    if not values:
        return 0.0
    return sum(looks_numeric(v, table.decimal_comma) for v in values) / len(values)


def suggest_mapping(spec: ToolSpec, table: ParsedTable) -> dict[str, int | None]:
    headers = [normalise_label(h) for h in table.headers] if table.has_header else [""] * len(table.headers)
    used: set[int] = set()
    mapping: dict[str, int | None] = {}
    shares = {i: _numeric_share(table, i) for i in range(len(table.headers))}
    numeric = {i: s >= 0.8 for i, s in shares.items()}
    # a column matched BY NAME may hold a few bad cells ("unknown" among counts): accept it when most cells are
    # numbers, so that validation names the bad cells instead of reporting that the file has no numbers at all
    mostly_numeric = {i: s >= 0.5 for i, s in shares.items()}
    # 1) exact name/alias match, 2) partial match — a number column is never matched to a text column, and a text
    # field takes a column of numbers only by exact name ("عدد العيوب" must not become the defect *type*)
    for strict in (True, False):
        for col in spec.columns:
            if col.key in mapping:
                continue
            words = col.match_words()
            want_numeric = col.type in ("number", "integer")
            for i, h in enumerate(headers):
                if i in used or not h or (want_numeric and not mostly_numeric[i]):
                    continue
                if not strict and col.type in ("string", "text") and numeric[i]:
                    continue
                if (h in words) if strict else any(w and len(w) > 2 and (w in h or h in w) for w in words):
                    mapping[col.key] = i
                    used.add(i)
                    break
    # 3) fill required columns by data type, left to right (clearly numeric columns first, then mostly numeric ones)
    for col in spec.columns:
        if col.key in mapping or not col.required:
            continue
        want_numeric = col.type in ("number", "integer")
        kinds = (numeric, mostly_numeric) if want_numeric else (numeric,)
        for kind in kinds:
            pick = next((i for i in range(len(table.headers)) if i not in used and kind[i] == want_numeric), None)
            if pick is not None:
                mapping[col.key] = pick
                used.add(pick)
                break
    for col in spec.columns:
        mapping.setdefault(col.key, None)
    return mapping


def header_fit(spec: ToolSpec, headers: list[str], numeric: list[bool]) -> float:
    """0..1: how well a file's column names (and kinds) match a tool's required columns."""
    required = [c for c in spec.columns if c.required]
    if not required or not headers:
        return 0.0
    norm = [normalise_label(h) for h in headers]
    used: set[int] = set()
    score = 0.0
    for col in required:
        words = col.match_words()
        want_numeric = col.type in ("number", "integer")
        best, best_i = 0.0, -1
        for i, h in enumerate(norm):
            if i in used or not h:
                continue
            s = 1.0 if h in words else 0.7 if any(w and len(w) > 2 and (w in h or h in w) for w in words) else 0.0
            if s and want_numeric != numeric[i]:
                s *= 0.4
            if s > best:
                best, best_i = s, i
        if best_i >= 0:
            used.add(best_i)
        score += best
    return score / len(required)


def sheet_scorer(spec: ToolSpec):
    """Ranks workbook sheets for one tool: matching column names first, then the right kinds of data."""
    needs_numeric = any(c.type in ("number", "integer") and c.required for c in spec.columns)

    def score(table: ParsedTable, kind: str) -> float:
        numeric = numeric_columns(table)
        fit = header_fit(spec, table.headers if table.has_header else [], numeric)
        s = 6.0 * fit
        if needs_numeric:
            s += 3.0 if any(numeric) else -6.0
        elif kind == "text":
            s += 1.0
        return s

    return score


def _labels(field, lang: str) -> str:
    return field.label[lang]


def check_mapping(spec: ToolSpec, table: ParsedTable, mapping: dict[str, Any]) -> list[dict[str, Any]]:
    """Column-level problems, reported once per column with the sheet name and where the numbers are instead."""
    if not spec.columns:
        return []
    where = f' in sheet "{table.sheet}"' if table.sheet else ""
    where_ar = f' في الورقة "{table.sheet}"' if table.sheet else ""
    other = [s["name"] for s in table.sheets if s.get("kind") == "data" and s["name"] != table.sheet]
    hint_en = f' Sheets with numbers: {", ".join(other)}.' if other else ""
    hint_ar = f' الأوراق التي تحتوي على أرقام: {"، ".join(other)}.' if other else ""
    numeric_flags = numeric_columns(table)
    needs = [c for c in spec.columns if c.required and c.type in ("number", "integer")]
    # "text only" is said only when no column is even mostly numbers; one bad cell is reported per cell instead
    if needs and not any(_numeric_share(table, i) >= 0.5 for i in range(len(table.headers))):
        names_en = ", ".join(_labels(c, "en") for c in needs)
        names_ar = "، ".join(_labels(c, "ar") for c in needs)
        return [{"code": "no_numeric_data",
                 "message": {"en": f'The data{where} contains text only, no numbers. This tool needs numbers for: {names_en}.{hint_en}',
                             "ar": f"البيانات{where_ar} نصوص فقط بلا أرقام، وهذه الأداة تحتاج إلى أرقام في: {names_ar}.{hint_ar}"}}]
    errors = []
    for c in spec.columns:
        idx = mapping.get(c.key)
        if idx is None or idx == "":
            if c.required:
                cols = ", ".join(table.headers[:12])
                errors.append({"code": "column_missing", "column": c.key, "message": {
                    "en": f'No column{where} was matched to "{_labels(c, "en")}". Choose it on the column-matching screen. Columns found: {cols}.{hint_en}',
                    "ar": f'لم يُطابَق أي عمود{where_ar} مع "{_labels(c, "ar")}". اختره في شاشة مطابقة الأعمدة. الأعمدة الموجودة: {cols}.{hint_ar}'}})
            continue
        idx = int(idx)
        if c.type in ("number", "integer") and 0 <= idx < len(numeric_flags) and _numeric_share(table, idx) < 0.5:
            col = table.headers[idx]
            errors.append({"code": "column_not_numeric", "column": c.key, "message": {
                "en": f'Column "{col}"{where} contains text, not numbers, so it cannot be used as "{_labels(c, "en")}". Choose a column with numbers.{hint_en}',
                "ar": f'العمود "{col}"{where_ar} يحتوي على نصوص وليس أرقامًا، فلا يمكن استخدامه كـ "{_labels(c, "ar")}". اختر عمودًا يحتوي على أرقام.{hint_ar}'}})
    return errors


def profile_table(table: ParsedTable) -> dict[str, Any]:
    """Compact description of an uploaded table: used for recommendations and shown to the AI assistant."""
    kinds = []
    for i, h in enumerate(table.headers):
        values = [r[i] for r in table.rows if i < len(r) and r[i].strip()]
        share = _numeric_share(table, i)
        kinds.append({"name": h, "numeric": share >= 0.8, "distinct": len(set(values)), "filled": len(values)})
    return {"headers": table.headers, "columns": kinds, "row_count": len(table.rows), "has_header": table.has_header,
            "rows": table.rows[:15], "sheet": table.sheet, "sheets": table.sheets, "notes": table.notes[:40]}


def apply_mapping(spec: ToolSpec, table: ParsedTable, mapping: dict[str, Any]) -> list[dict[str, Any]]:
    clean: dict[str, int] = {}
    for col in spec.columns:
        idx = mapping.get(col.key)
        if idx is None or idx == "":
            continue
        idx = int(idx)
        if 0 <= idx < len(table.headers):
            clean[col.key] = idx
    return [{key: (row[idx] if idx < len(row) else "") for key, idx in clean.items()} for row in table.rows]
