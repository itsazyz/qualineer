"""Data preparation plans: how an uploaded table becomes the input rows of one tool.

The AI assistant reads a compact profile of the file and proposes a plan (which sheet, which columns, which rows to
keep, and whether rows must be counted/summed per category or wide columns turned into one column). This module
checks that plan against the file and the tool, explains it in plain words, and executes it. The assistant never
supplies data values: every cell comes from the file and every count, sum or mean is computed here.
"""
from __future__ import annotations

import re
from collections import Counter, OrderedDict
from typing import Any

from ..engine.base import ToolSpec, err
from .parser import ParsedTable, parse_number

OPS = ("direct", "aggregate", "unpivot")
AGGS = ("count", "sum", "mean", "min", "max")
FILTER_OPS = ("equals", "not_equals")
NUMERIC_TYPES = ("number", "integer")

_DATE = re.compile(r"^\s*(\d{1,4}[-/.]\d{1,2}[-/.]\d{1,4})([ T]\d{1,2}:\d{2}(:\d{2})?)?\s*$")


def _cell(row: list[str], i: int) -> str:
    return row[i].strip() if 0 <= i < len(row) and row[i] is not None else ""


def _num_text(x: float) -> str:
    if float(x).is_integer() and abs(x) < 1e15:
        return str(int(x))
    return repr(round(float(x), 6))


def _clip(s: str, n: int = 60) -> str:
    s = str(s)
    return s if len(s) <= n else s[: n - 1] + "…"


def column_profile(table: ParsedTable) -> list[dict[str, Any]]:
    """Per column: kind, fill, distinct values and either a numeric range or the most common values."""
    out = []
    for i, h in enumerate(table.headers):
        values = [_cell(r, i) for r in table.rows]
        values = [v for v in values if v]
        nums = [n for n in (parse_number(v, table.decimal_comma) for v in values) if n is not None]
        share = len(nums) / len(values) if values else 0.0
        counts = Counter(values)
        kind = "number" if values and share >= 0.8 else "date" if values and sum(bool(_DATE.match(v)) for v in values) / len(values) >= 0.8 else "text"
        p: dict[str, Any] = {"index": i, "name": h or f"(column {i + 1})", "kind": kind, "filled": len(values),
                             "empty": len(table.rows) - len(values), "distinct": len(counts)}
        if kind == "number" and nums:
            p.update({"min": round(min(nums), 6), "max": round(max(nums), 6), "mean": round(sum(nums) / len(nums), 6),
                      "integers": all(float(n).is_integer() for n in nums)})
        else:
            p["top_values"] = [{"value": _clip(v), "rows": c} for v, c in counts.most_common(15)]
        out.append(p)
    return out


def table_payload(table: ParsedTable, sample: int = 20) -> dict[str, Any]:
    """What the assistant sees of one sheet: structure, column profiles and the first rows."""
    return {
        "sheet": table.sheet,
        "has_header": table.has_header,
        "row_count": len(table.rows),
        "columns": column_profile(table),
        "first_rows": [[_clip(c, 40) for c in r] for r in table.rows[:sample]],
    }


# --------------------------------------------------------------------------- plan normalisation and checks

def normalise_plan(raw: dict[str, Any]) -> dict[str, Any]:
    """Accepts the assistant's array-shaped reply (or a stored plan) and returns the canonical plan."""
    cols = raw.get("columns")
    if isinstance(cols, list):
        cols = {c.get("column"): c.get("source_index") for c in cols if isinstance(c, dict) and c.get("column")}
    measure = raw.get("measure") or None
    if isinstance(measure, dict) and (not measure.get("column") or measure.get("agg") in (None, "", "none")):
        measure = None
    if isinstance(measure, dict):
        measure = {"column": str(measure.get("column")), "agg": measure.get("agg"), "source": measure.get("source", measure.get("source_index"))}
    filters = []
    for f in raw.get("filters") or []:
        if isinstance(f, dict):
            filters.append({"source": f.get("source", f.get("source_index")), "op": f.get("op"), "values": [str(v) for v in (f.get("values") or [])][:30]})
    values = raw.get("values", raw.get("value_columns")) or []
    return {
        "op": raw.get("op") or "direct",
        "columns": {str(k): v for k, v in (cols or {}).items()},
        "filters": filters[:6],
        "measure": measure,
        "values": [v for v in values if isinstance(v, int) and not isinstance(v, bool)][:60],
        "value_column": raw.get("value_column") or None,
        "name_column": raw.get("name_column") or None,
    }


def _label(spec: ToolSpec, key: str, lang: str) -> str:
    for c in spec.columns:
        if c.key == key:
            return c.label[lang]
    return key


def check_plan(spec: ToolSpec, table: ParsedTable, plan: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]], list[dict[str, str]]]:
    """Returns (clean plan, errors, notes). Unusable parts are errors; harmless slips are repaired and noted."""
    width = len(table.headers)
    cols = {c.key: c for c in spec.columns}
    errors: list[dict[str, Any]] = []
    notes: list[dict[str, str]] = []
    in_range = lambda i: isinstance(i, int) and not isinstance(i, bool) and 0 <= i < width  # noqa: E731
    hdr = lambda i: table.headers[i] or f"#{i + 1}"  # noqa: E731

    op = plan.get("op")
    if op not in OPS:
        return plan, [err("plan_op", f"Unknown preparation step \"{op}\".", f"خطوة تجهيز غير معروفة \"{op}\".")], notes

    columns: dict[str, int | None] = {}
    for key, idx in (plan.get("columns") or {}).items():
        if key not in cols:
            continue
        if idx is None:
            columns[key] = None
        elif in_range(idx):
            columns[key] = idx
        else:
            errors.append(err("plan_index", f"Column number {idx} does not exist in the file.", f"العمود رقم {idx} غير موجود في الملف.", column=key))

    # Filters may only use values that really occur in the column (case and spacing ignored).
    filters = []
    for f in plan.get("filters") or []:
        src, fop = f.get("source"), f.get("op")
        if not in_range(src) or fop not in FILTER_OPS:
            notes.append({"en": "A row filter that did not match the file was ignored.", "ar": "تم تجاهل شرط تصفية لا يطابق الملف."})
            continue
        present = {_cell(r, src).casefold(): _cell(r, src) for r in table.rows}
        kept = [present[v.strip().casefold()] for v in f.get("values") or [] if v.strip().casefold() in present]
        if not kept:
            notes.append({"en": f"A filter on \"{hdr(src)}\" was ignored: its values are not in that column.",
                          "ar": f"تم تجاهل تصفية على \"{hdr(src)}\" لأن قيمها غير موجودة في هذا العمود."})
            continue
        filters.append({"source": src, "op": fop, "values": kept})

    measure = None
    values: list[int] = []
    value_column = name_column = None
    covered = {k for k, v in columns.items() if v is not None}

    if op == "aggregate":
        m = plan.get("measure") or {}
        mcol, agg, msrc = m.get("column"), m.get("agg"), m.get("source")
        if mcol not in cols or cols[mcol].type not in NUMERIC_TYPES:
            errors.append(err("plan_measure", "Grouping needs a number column of the tool to receive the count or total.",
                              "التجميع يحتاج إلى عمود رقمي في الأداة ليستقبل العدد أو المجموع."))
        elif agg not in AGGS:
            errors.append(err("plan_agg", f"Unknown calculation \"{agg}\".", f"عملية حساب غير معروفة \"{agg}\"."))
        elif agg != "count" and not in_range(msrc):
            errors.append(err("plan_measure_source", f"Choose the file column to {agg}.", "اختر عمود الملف الذي سيُحسب.", column=mcol))
        else:
            if agg != "count":
                cells = [_cell(r, msrc) for r in table.rows]
                cells = [c for c in cells if c]
                ok = sum(parse_number(c, table.decimal_comma) is not None for c in cells)
                if not cells or ok / len(cells) < 0.5:
                    errors.append(err("plan_measure_text", f"Column \"{hdr(msrc)}\" holds text, so it cannot be summed or averaged.",
                                      f"العمود \"{hdr(msrc)}\" يحتوي على نصوص، فلا يمكن جمعه أو حساب متوسطه.", column=mcol))
            measure = {"column": mcol, "agg": agg, "source": msrc if agg != "count" else None}
            columns.pop(mcol, None)
            covered.discard(mcol)
            covered.add(mcol)
        if not any(v is not None for v in columns.values()):
            errors.append(err("plan_group", "Grouping needs at least one file column to group by.", "التجميع يحتاج إلى عمود واحد على الأقل للتجميع حسبه."))
    elif op == "unpivot":
        values = [v for v in plan.get("values") or [] if in_range(v) and v not in columns.values()]
        value_column = plan.get("value_column")
        name_column = plan.get("name_column")
        if not values:
            errors.append(err("plan_values", "Choose the columns that hold the values to stack.", "اختر الأعمدة التي تحتوي على القيم المراد دمجها في عمود واحد."))
        if value_column not in cols or cols[value_column].type not in NUMERIC_TYPES and cols[value_column].type not in ("string", "text"):
            errors.append(err("plan_value_column", "The stacked values need a tool column to go into.", "القيم المدمجة تحتاج إلى عمود في الأداة لتوضع فيه."))
        else:
            columns.pop(value_column, None)
            covered.add(value_column)
        if name_column is not None:
            if name_column not in cols or name_column == value_column:
                notes.append({"en": "The column-name target was not a valid tool column and was ignored.", "ar": "تم تجاهل وجهة أسماء الأعمدة لأنها ليست عمودًا صالحًا في الأداة."})
                name_column = None
            else:
                columns.pop(name_column, None)
                covered.add(name_column)

    missing = [c for c in spec.columns if c.required and c.key not in covered]
    for c in missing:
        errors.append(err("plan_missing", f"No file data was linked to the required field \"{c.label['en']}\".",
                          f"لم تُربط أي بيانات من الملف بالحقل المطلوب \"{c.label['ar']}\".", column=c.key))
    if op == "direct":
        for key, idx in columns.items():
            if idx is None or cols[key].type not in NUMERIC_TYPES:
                continue
            cells = [c for c in (_cell(r, idx) for r in table.rows) if c]
            if cells and sum(parse_number(c, table.decimal_comma) is not None for c in cells) / len(cells) < 0.5:
                errors.append(err("plan_not_numeric", f"Column \"{hdr(idx)}\" holds text, not numbers, so it cannot fill \"{cols[key].label['en']}\".",
                                  f"العمود \"{hdr(idx)}\" يحتوي على نصوص لا أرقام، فلا يمكن أن يملأ \"{cols[key].label['ar']}\".", column=key))

    clean = {"op": op, "columns": columns, "filters": filters, "measure": measure, "values": values,
             "value_column": value_column, "name_column": name_column}
    return clean, errors, notes


# --------------------------------------------------------------------------- execution

def _keep(row: list[str], filters: list[dict[str, Any]]) -> bool:
    for f in filters:
        v = _cell(row, f["source"]).casefold()
        wanted = {x.casefold() for x in f["values"]}
        if (v in wanted) != (f["op"] == "equals"):
            return False
    return True


def apply_plan(spec: ToolSpec, table: ParsedTable, plan: dict[str, Any], limit: int = 20000) -> list[dict[str, str]]:
    """Executes a checked plan. Output cells are strings, exactly like rows read from a file."""
    rows = [r for r in table.rows if _keep(r, plan["filters"])]
    cols = {k: v for k, v in plan["columns"].items() if v is not None}
    op = plan["op"]
    out: list[dict[str, str]] = []
    if op == "direct":
        out = [{k: _cell(r, i) for k, i in cols.items()} for r in rows]
    elif op == "aggregate":
        m = plan["measure"]
        groups: OrderedDict[tuple[str, ...], list[float]] = OrderedDict()
        sizes: Counter = Counter()
        display: dict[tuple[str, ...], tuple[str, ...]] = {}
        keys = list(cols)
        for r in rows:
            shown = tuple(_cell(r, cols[k]) for k in keys)
            if not any(shown):
                continue
            g = tuple(s.casefold() for s in shown)
            display.setdefault(g, shown)
            groups.setdefault(g, [])
            sizes[g] += 1
            if m["agg"] != "count":
                n = parse_number(_cell(r, m["source"]), table.decimal_comma)
                if n is not None:
                    groups[g].append(n)
        for g, nums in groups.items():
            if m["agg"] == "count":
                value = float(sizes[g])
            elif not nums:
                continue
            elif m["agg"] == "sum":
                value = sum(nums)
            elif m["agg"] == "mean":
                value = sum(nums) / len(nums)
            elif m["agg"] == "min":
                value = min(nums)
            else:
                value = max(nums)
            row = dict(zip(keys, display[g]))
            row[m["column"]] = _num_text(value)
            out.append(row)
    elif op == "unpivot":
        for r in rows:
            base = {k: _cell(r, i) for k, i in cols.items()}
            for idx in plan["values"]:
                v = _cell(r, idx)
                if not v:
                    continue
                row = dict(base)
                row[plan["value_column"]] = v
                if plan.get("name_column"):
                    row[plan["name_column"]] = table.headers[idx] or f"#{idx + 1}"
                out.append(row)
    return out[:limit]


# --------------------------------------------------------------------------- plain-language explanation

AGG_WORDS = {
    "count": ("counted the rows", "عُدّت الصفوف"),
    "sum": ("added up \"{src}\"", "جُمعت قيم \"{src}\""),
    "mean": ("took the average of \"{src}\"", "حُسب متوسط \"{src}\""),
    "min": ("took the smallest \"{src}\"", "أُخذت أصغر قيمة في \"{src}\""),
    "max": ("took the largest \"{src}\"", "أُخذت أكبر قيمة في \"{src}\""),
}


def describe_plan(spec: ToolSpec, table: ParsedTable, plan: dict[str, Any], out_rows: int) -> list[dict[str, str]]:
    """Step-by-step account of what was done to the file, generated from the plan itself (not by the AI)."""
    hdr = lambda i: table.headers[i] or f"#{i + 1}"  # noqa: E731
    steps: list[dict[str, str]] = []
    if table.sheet:
        steps.append({"en": f"Read the sheet \"{table.sheet}\" ({len(table.rows)} rows).", "ar": f"قُرئت الورقة \"{table.sheet}\" (عدد الصفوف: {len(table.rows)})."})
    else:
        steps.append({"en": f"Read {len(table.rows)} rows from the file.", "ar": f"قُرئت صفوف الملف (العدد: {len(table.rows)})."})
    for f in plan["filters"]:
        vals = ", ".join(f["values"][:5])
        vals_ar = "، ".join(f["values"][:5])
        if f["op"] == "equals":
            steps.append({"en": f"Kept only the rows where \"{hdr(f['source'])}\" is {vals}.", "ar": f"أُبقيت الصفوف التي يكون فيها \"{hdr(f['source'])}\" = {vals_ar} فقط."})
        else:
            steps.append({"en": f"Left out the rows where \"{hdr(f['source'])}\" is {vals}.", "ar": f"استُبعدت الصفوف التي يكون فيها \"{hdr(f['source'])}\" = {vals_ar}."})
    cols = {k: v for k, v in plan["columns"].items() if v is not None}
    links_en = "; ".join(f"\"{hdr(i)}\" → {_label(spec, k, 'en')}" for k, i in cols.items())
    links_ar = "؛ ".join(f"\"{hdr(i)}\" ← {_label(spec, k, 'ar')}" for k, i in cols.items())
    if plan["op"] == "direct":
        if links_en:
            steps.append({"en": f"Linked the columns: {links_en}.", "ar": f"رُبطت الأعمدة: {links_ar}."})
    elif plan["op"] == "aggregate":
        m = plan["measure"]
        src = hdr(m["source"]) if m.get("source") is not None else ""
        by_en = ", ".join(f"\"{hdr(i)}\"" for i in cols.values())
        by_ar = "، ".join(f"\"{hdr(i)}\"" for i in cols.values())
        en, ar = AGG_WORDS[m["agg"]]
        steps.append({"en": f"Grouped the rows by {by_en} and {en.format(src=src)} in each group → {_label(spec, m['column'], 'en')}.",
                      "ar": f"جُمّعت الصفوف حسب {by_ar}، ثم {ar.format(src=src)} في كل مجموعة ← {_label(spec, m['column'], 'ar')}."})
        steps.append({"en": f"Linked the group columns: {links_en}.", "ar": f"رُبطت أعمدة التجميع: {links_ar}."})
    else:
        names = [hdr(i) for i in plan["values"]]
        shown_en = ", ".join(f"\"{n}\"" for n in names[:6]) + ("…" if len(names) > 6 else "")
        shown_ar = "، ".join(f"\"{n}\"" for n in names[:6]) + ("…" if len(names) > 6 else "")
        en = f"Stacked the {len(names)} columns {shown_en} into one column → {_label(spec, plan['value_column'], 'en')}, one row per value"
        ar = f"دُمجت الأعمدة الـ{len(names)} {shown_ar} في عمود واحد ← {_label(spec, plan['value_column'], 'ar')}، صف لكل قيمة"
        if plan.get("name_column"):
            en += f"; each column's name goes to {_label(spec, plan['name_column'], 'en')}"
            ar += f"، ويوضع اسم كل عمود في {_label(spec, plan['name_column'], 'ar')}"
        steps.append({"en": en + ".", "ar": ar + "."})
        if links_en:
            steps.append({"en": f"Kept alongside each value: {links_en}.", "ar": f"أُبقي مع كل قيمة: {links_ar}."})
    steps.append({"en": f"Result: {out_rows} rows ready for the tool.", "ar": f"النتيجة: بيانات جاهزة للأداة (عدد الصفوف: {out_rows})."})
    return steps
