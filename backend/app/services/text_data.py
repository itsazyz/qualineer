"""Reads data written inside a problem description, without the AI assistant.

Three shapes are recognised, in this order:
* a pasted table — two or more lines split by tabs, semicolons, pipes or commas into the same number of fields;
* a list of label/number pairs — "scratches 330, dents 260, mislabels 170" or "خدوش: ٣٣٠، انبعاجات: ٢٦٠";
* a run of five or more numbers — "measurements: 10.1, 10.2, 9.9, 10.0, 10.3".

Only values literally present in the text are returned; nothing is guessed.
"""
from __future__ import annotations

import re
from typing import Any

from .parser import ARABIC_DIGITS, ParseError, ParsedTable, looks_numeric, parse_text

_NUM = r"-?\d+(?:[.,]\d+)?"
_PAIR = re.compile(
    rf"(?P<label>[^\W\d_][^\d\n:=،,;()\[\]]{{0,40}}?)\s*[:=\-–]?\s*(?P<num>{_NUM})(?:\s*(?:%|pcs|units?|times|قطعة|قطع|مرة|مرات|حالة|حالات))?(?![\d.,]\d)",
    re.I)
# pairs belong to one list only when a separator stands between them ("خط 3 توقف 4 مرات" is a sentence, not a list)
_BETWEEN = re.compile(r"^[ \t.\-–]*(?:[,،;\n|/]|\b(?:and|then)\b|و)[\s,،;.\-–/|]*(?:\b(?:and|then)\b|و)?[\s,،;.\-–/|]*$", re.I)
_VALUES = re.compile(rf"{_NUM}(?:\s*[,،;\s]\s*{_NUM}){{4,}}")
_LEADING_WORDS = re.compile(r"^(?:and|then|also|with|و|ثم|مع)\s+", re.I)
_YEAR = re.compile(r"^(19|20)\d\d$")


def _table(text: str) -> ParsedTable | None:
    lines = [ln for ln in text.splitlines() if ln.strip()]
    for delim in ("\t", ";", "|", ","):
        block: list[str] = []
        best: list[str] = []
        for ln in lines + [""]:
            n = ln.count(delim)
            if n and (not block or n == block[0].count(delim)):
                block.append(ln)
                continue
            if len(block) > len(best):
                best = block
            block = [ln] if n else []
        if len(best) >= 2:
            try:
                table = parse_text("\n".join(best), delimiter=delim)
            except ParseError:
                continue
            if table.rows and len(table.headers) >= 2:
                return table
    return None


def _pairs(text: str) -> list[tuple[str, str]]:
    matches = [m for m in _PAIR.finditer(text)]
    runs: list[list[re.Match]] = []
    for m in matches:
        if runs and _BETWEEN.match(text[runs[-1][-1].end(): m.start()]):
            runs[-1].append(m)
        else:
            runs.append([m])
    best = max(runs, key=len, default=[])
    out: list[tuple[str, str]] = []
    for m in best:
        label = _LEADING_WORDS.sub("", m["label"].strip(" -–:")).strip()
        if not label or len(label.split()) > 5 or _YEAR.match(m["num"]):
            continue
        out.append((label, m["num"]))
    if len(out) < 2 or len({lbl.casefold() for lbl, _ in out}) < len(out):
        return []
    return out


def extract_table(description: str) -> dict[str, Any] | None:
    """{"source", "headers", "rows"} for data found in the description, or None."""
    text = (description or "").translate(ARABIC_DIGITS).replace("٫", ".").replace("٬", ",")
    if not text.strip():
        return None
    table = _table(text)
    if table and any(looks_numeric(c) for r in table.rows for c in r):
        return {"source": "table", "headers": table.headers, "rows": table.rows}
    pairs = _pairs(text)
    if pairs:
        arabic = bool(re.search(r"[؀-ۿ]", description))
        return {"source": "pairs", "headers": ["الفئة", "العدد"] if arabic else ["Category", "Count"],
                "rows": [[lbl, num] for lbl, num in pairs]}
    run = max((m.group(0) for m in _VALUES.finditer(text)), key=len, default="")
    if run:
        values = [v for v in re.split(r"\s*[,،;\s]\s*", run.strip()) if v]
        arabic = bool(re.search(r"[؀-ۿ]", description))
        return {"source": "values", "headers": ["القيمة" if arabic else "Value"], "rows": [[v] for v in values]}
    if table and table.delimiter != ",":  # a text-only table (ideas, steps) — never prose lines that happen to contain commas
        return {"source": "table", "headers": table.headers, "rows": table.rows}
    return None


def as_csv(data: dict[str, Any]) -> str:
    def cell(v: str) -> str:
        return f'"{v.replace(chr(34), chr(34) * 2)}"' if any(ch in v for ch in ',"\n') else v

    return "\n".join(",".join(cell(str(c)) for c in row) for row in [data["headers"], *data["rows"]]) + "\n"


def describe(description: str) -> dict[str, Any] | None:
    """extract_table plus a CSV copy the web app can treat as an uploaded file."""
    data = extract_table(description)
    if data:
        data["csv"] = as_csv(data)
    return data
