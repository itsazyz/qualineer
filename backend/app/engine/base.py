"""Engine primitives: field specs, tool specs, validation and the result builder."""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Callable

from ..services.parser import normalise_label, parse_number

Lang = dict[str, str]


def L(en: str, ar: str) -> Lang:
    return {"en": en, "ar": ar}


def opt(value: str, en: str, ar: str, *aliases: str) -> dict[str, Any]:
    return {"value": value, "label": L(en, ar), "aliases": list(aliases)}


YES_NO = [opt("yes", "Yes", "نعم", "y", "true", "1", "نعم", "صح"), opt("no", "No", "لا", "n", "false", "0", "لا", "خطأ")]


@dataclass
class Field:
    key: str
    label: Lang
    type: str = "string"  # string | text | number | integer | select
    required: bool = True
    min: float | None = None
    max: float | None = None
    options: list[dict[str, Any]] | None = None
    aliases: list[str] = field(default_factory=list)
    help: Lang | None = None
    default: Any = None

    def to_schema(self) -> dict[str, Any]:
        d: dict[str, Any] = {"key": self.key, "label": self.label, "type": self.type, "required": self.required}
        for attr in ("min", "max", "help", "default"):
            v = getattr(self, attr)
            if v is not None:
                d[attr] = v
        if self.options:
            d["options"] = [{"value": o["value"], "label": o["label"]} for o in self.options]
        if self.aliases:
            d["aliases"] = self.aliases
        return d

    def match_words(self) -> set[str]:
        words = {self.key, self.label["en"], self.label["ar"], *self.aliases}
        return {normalise_label(w) for w in words if w}


@dataclass
class ToolSpec:
    slug: str
    columns: list[Field]
    run: Callable[..., "Result"]
    params: list[Field] = field(default_factory=list)
    min_rows: int = 1
    example_rows: list[dict[str, Any]] = field(default_factory=list)
    example_params: dict[str, Any] = field(default_factory=dict)
    engine_kind: str = "calculation"  # calculation | worksheet
    version: str = "1.0.0"
    outputs: list[str] = field(default_factory=lambda: ["metrics", "tables", "charts", "insights"])

    def inputs_schema(self) -> dict[str, Any]:
        return {
            "columns": [c.to_schema() for c in self.columns],
            "params": [p.to_schema() for p in self.params],
            "min_rows": self.min_rows,
            "example": {"rows": self.example_rows, "params": self.example_params},
        }

    def outputs_schema(self) -> dict[str, Any]:
        return {
            "modes": ["success", "failed_validation"],
            "sections": self.outputs,
            "metric": {"key": "string", "label": "L10n", "value": "number|string", "unit": "string?"},
            "table": {"key": "string", "title": "L10n", "columns": "[{key,label}]", "rows": "[object]"},
            "chart": {"key": "string", "title": "L10n", "figures": {"en": "plotly", "ar": "plotly"}},
            "insight": {"id": "string", "severity": "info|positive|warning|critical", "text": "L10n"},
        }


class ValidationFailed(Exception):
    def __init__(self, errors: list[dict[str, Any]]):
        super().__init__("validation failed")
        self.errors = errors


def err(code: str, en: str, ar: str, row: int | None = None, column: str | None = None) -> dict[str, Any]:
    e: dict[str, Any] = {"code": code, "message": L(en, ar)}
    if row is not None:
        e["row"] = row
    if column is not None:
        e["column"] = column
    return e


def fail(code: str, en: str, ar: str, **kw) -> None:
    raise ValidationFailed([err(code, en, ar, **kw)])


# --------------------------------------------------------------------------- coercion

def _option_lookup(f: Field) -> tuple[dict[str, str], dict[str, str]]:
    """(exact, normalised) lookups. Exact wins so that \"-1\" and \"1\" stay distinct."""
    exact: dict[str, str] = {}
    loose: dict[str, str] = {}
    for o in f.options or []:
        for word in (o["value"], o["label"]["en"], o["label"]["ar"], *o.get("aliases", [])):
            exact.setdefault(str(word).strip().casefold(), o["value"])
            key = normalise_label(str(word))
            if key:
                loose.setdefault(key, o["value"])
    return exact, loose


def coerce_value(f: Field, raw: Any, decimal_comma: bool = False) -> tuple[Any, dict | None]:
    """Returns (value, error_message). ``None`` value means empty."""
    if raw is None or (isinstance(raw, str) and not raw.strip()):
        return None, None
    label_en, label_ar = f.label["en"], f.label["ar"]
    if f.type in ("number", "integer"):
        num = parse_number(raw, decimal_comma)
        if num is None:
            return None, L(f"\"{raw}\" is not a number in \"{label_en}\".", f"القيمة \"{raw}\" في \"{label_ar}\" ليست رقمًا.")
        if f.type == "integer":
            if not float(num).is_integer():
                return None, L(f"\"{label_en}\" must be a whole number (got {raw}).", f"يجب أن تكون \"{label_ar}\" عددًا صحيحًا (القيمة {raw}).")
            num = int(num)
        if f.min is not None and num < f.min:
            return None, L(f"\"{label_en}\" must be at least {fmt(f.min)} (got {raw}).", f"يجب ألا تقل \"{label_ar}\" عن {fmt(f.min)} (القيمة {raw}).")
        if f.max is not None and num > f.max:
            return None, L(f"\"{label_en}\" must be at most {fmt(f.max)} (got {raw}).", f"يجب ألا تزيد \"{label_ar}\" عن {fmt(f.max)} (القيمة {raw}).")
        return num, None
    if f.type == "select":
        exact, loose = _option_lookup(f)
        text = str(raw).strip()
        if isinstance(raw, float) and raw.is_integer():
            text = str(int(raw))
        value = exact.get(text.casefold()) or loose.get(normalise_label(text))
        if value is None:
            allowed = ", ".join(o["label"]["en"] for o in f.options or [])
            allowed_ar = "، ".join(o["label"]["ar"] for o in f.options or [])
            return None, L(f"\"{raw}\" is not a valid choice for \"{label_en}\". Use: {allowed}.",
                           f"\"{raw}\" ليست قيمة مقبولة في \"{label_ar}\". القيم المقبولة: {allowed_ar}.")
        return value, None
    text = str(raw).strip()
    limit = 2000 if f.type == "text" else 300
    if len(text) > limit:
        return None, L(f"\"{label_en}\" is longer than {limit} characters.", f"\"{label_ar}\" أطول من {limit} حرفًا.")
    return text, None


def coerce_rows(spec: ToolSpec, rows: list[dict[str, Any]], decimal_comma: bool = False) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    clean: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    for idx, raw in enumerate(rows, start=1):
        if not any(str(raw.get(c.key, "") or "").strip() for c in spec.columns):
            continue  # fully blank row
        out: dict[str, Any] = {"_row": idx}
        for c in spec.columns:
            value, message = coerce_value(c, raw.get(c.key), decimal_comma)
            if message:
                errors.append({"code": "invalid_value", "row": idx, "column": c.key, "message": message})
            elif value is None and c.required:
                errors.append({"code": "missing_value", "row": idx, "column": c.key,
                               "message": L(f"\"{c.label['en']}\" is required.", f"الحقل \"{c.label['ar']}\" مطلوب.")})
            out[c.key] = value if value is not None else c.default
        clean.append(out)
    if spec.columns and not errors and len(clean) < spec.min_rows:
        if not clean:
            errors.append(err("no_rows", "No data rows were provided.", "لم تُدخل أي صفوف بيانات."))
        else:
            errors.append(err("too_few_rows", f"At least {spec.min_rows} rows are needed (got {len(clean)}).",
                              f"يلزم {spec.min_rows} صفوف على الأقل (المُدخل {len(clean)})."))
    return clean, errors


def coerce_params(spec: ToolSpec, params: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    out: dict[str, Any] = {}
    errors: list[dict[str, Any]] = []
    for p in spec.params:
        value, message = coerce_value(p, (params or {}).get(p.key))
        if message:
            errors.append({"code": "invalid_param", "column": p.key, "message": message})
        elif value is None and p.required and p.default is None:
            errors.append({"code": "missing_param", "column": p.key,
                           "message": L(f"\"{p.label['en']}\" is required.", f"الحقل \"{p.label['ar']}\" مطلوب.")})
        out[p.key] = value if value is not None else p.default
    return out, errors


# --------------------------------------------------------------------------- formatting

def fmt(x: Any, digits: int = 2) -> str:
    if x is None:
        return "—"
    if isinstance(x, bool):
        return str(x)
    if isinstance(x, int):
        return f"{x:,}"
    if isinstance(x, float):
        if not math.isfinite(x):
            return "—"
        if x.is_integer() and abs(x) < 1e15:
            return f"{int(x):,}"
        if abs(x) >= 1000:
            return f"{x:,.{min(digits, 1)}f}"
        if abs(x) < 0.01:
            return f"{x:.4g}"
        return f"{x:,.{digits}f}".rstrip("0").rstrip(".")
    return str(x)


def pct(x: float, digits: int = 1) -> str:
    return f"{x:.{digits}f}%"


def join_names(names: list[str], lang: str) -> str:
    if lang == "ar":
        return "، ".join(names)
    return ", ".join(names)


# --------------------------------------------------------------------------- result builder

def _finite(v: Any) -> Any:
    if isinstance(v, float):
        if not math.isfinite(v):
            return None
        if v.is_integer() and abs(v) < 1e15:
            return int(v)
    return v


class Result:
    def __init__(self) -> None:
        self.metrics: list[dict[str, Any]] = []
        self.tables: list[dict[str, Any]] = []
        self.charts: list[dict[str, Any]] = []
        self.insights: list[dict[str, Any]] = []
        self.summary: dict[str, Any] = {}
        self.warnings: list[dict[str, Any]] = []

    def metric(self, key: str, label: Lang, value: Any, unit: str | None = None, digits: int = 2,
               display: str | Lang | None = None) -> None:
        if isinstance(value, float):
            if not math.isfinite(value):
                raise ValidationFailed([err("non_finite", f"\"{label['en']}\" could not be computed from this data.",
                                            f"تعذّر حساب \"{label['ar']}\" من هذه البيانات.")])
            value = round(value, 6)
            if value.is_integer() and abs(value) < 1e15:
                value = int(value)
        m: dict[str, Any] = {"key": key, "label": label, "value": value,
                             "display": display if display is not None else fmt(value, digits) + (f" {unit}" if unit and unit != "%" else unit or "")}
        if unit:
            m["unit"] = unit
        self.metrics.append(m)
        self.summary[key] = value

    def table(self, key: str, title: Lang, columns: list[tuple[str, Lang]], rows: list[dict[str, Any]]) -> None:
        self.tables.append({
            "key": key,
            "title": title,
            "columns": [{"key": k, "label": lbl} for k, lbl in columns],
            "rows": [{k: _finite(v) for k, v in r.items()} for r in rows],
        })

    def chart(self, key: str, title: Lang, build: Callable[[str], dict[str, Any]]) -> None:
        self.charts.append({"key": key, "title": title, "figures": {"en": build("en"), "ar": build("ar")}})

    def insight(self, severity: str, en: str, ar: str, key: str | None = None) -> None:
        self.insights.append({"id": key or f"i{len(self.insights) + 1}", "severity": severity, "text": L(en, ar)})

    def warn(self, code: str, en: str, ar: str) -> None:
        self.warnings.append({"code": code, "message": L(en, ar)})

    def to_dict(self) -> dict[str, Any]:
        if not self.metrics and not self.tables:
            raise ValidationFailed([err("no_output", "The analysis produced no results for this data.",
                                        "لم ينتج التحليل أي نتائج لهذه البيانات.")])
        return {
            "status": "success",
            "summary": self.summary,
            "metrics": self.metrics,
            "tables": self.tables,
            "charts": self.charts,
            "insights": self.insights,
            "warnings": self.warnings,
            "errors": [],
        }
