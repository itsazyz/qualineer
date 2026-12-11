"""Tabular upload parsing: CSV / TSV / semicolon / pipe text, XLSX and JSON.

Guarantees:
* BOM, UTF-8, UTF-16 and Windows-1256 (Arabic) text is decoded.
* Delimiter is detected from the data; a line such as ``"Scratches,330"`` that was quoted as a
  whole is split into its fields instead of becoming a category called ``Scratches,330``.
* Header row is detected (and can be overridden by the caller).
* Numbers accept thousands separators, decimal commas, Arabic-Indic digits and the Arabic
  decimal/thousands marks.
"""
from __future__ import annotations

import csv
import io
import json
import math
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any, Callable

ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
CANDIDATE_DELIMITERS = [",", ";", "\t", "|"]
_THOUSANDS_COMMA = re.compile(r"^\d{1,3}(,\d{3})+(\.\d+)?$")
_THOUSANDS_DOT = re.compile(r"^\d{1,3}(\.\d{3})+(,\d+)?$")
_PLAIN_NUMBER = re.compile(r"^\d+(\.\d+)?([eE][+-]?\d+)?$|^\.\d+$")
# Currency written before a number ("SAR 1,200", "$40") and a unit after it ("330 pcs", "٣٣٠ قطعة", "12.5mm").
_CURRENCY_PREFIX = re.compile(r"^(?:[$€£¥]|sar|usd|eur|aed|egp|kwd|qar|ر\.?\s?س\.?|ريال|درهم)\s*", re.I)
_UNIT_SUFFIX = re.compile(r"(?:\s+[^\W\d_][^\W\d_.]*(?:\s[^\W\d_]+)?\.?|\s*(?:mm|cm|kg|ms|min|hrs?|pcs|ppm|°c|°f|[$€£¥]))$", re.I)


class ParseError(Exception):
    def __init__(self, code: str, en: str, ar: str):
        super().__init__(en)
        self.code = code
        self.message = {"en": en, "ar": ar}


@dataclass
class ParsedTable:
    headers: list[str]
    rows: list[list[str]]
    format: str
    delimiter: str | None = None
    encoding: str | None = None
    has_header: bool = True
    decimal_comma: bool = False
    warnings: list[dict[str, Any]] = field(default_factory=list)
    sheet: str | None = None  # worksheet used (Excel only)
    sheets: list[dict[str, Any]] = field(default_factory=list)  # every worksheet with its kind
    notes: list[str] = field(default_factory=list)  # text of descriptive sheets ("Read Me"), kept as context

    def to_dict(self, preview_rows: int | None = None) -> dict[str, Any]:
        rows = self.rows if preview_rows is None else self.rows[:preview_rows]
        return {
            "headers": self.headers,
            "rows": rows,
            "row_count": len(self.rows),
            "column_count": len(self.headers),
            "format": self.format,
            "delimiter": {"\t": "tab"}.get(self.delimiter or "", self.delimiter),
            "encoding": self.encoding,
            "has_header": self.has_header,
            "decimal_comma": self.decimal_comma,
            "warnings": self.warnings,
            "sheet": self.sheet,
            "sheets": self.sheets,
            "notes": self.notes,
        }


# --------------------------------------------------------------------------- numbers

def parse_number(value: Any, decimal_comma: bool = False) -> float | None:
    """Parse a user-supplied number. Returns None when the value is not a valid finite number."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        f = float(value)
        return f if math.isfinite(f) else None
    s = unicodedata.normalize("NFKC", str(value)).translate(ARABIC_DIGITS)
    s = s.replace("٫", ".").replace("٬", ",").replace("،", ",")  # Arabic decimal, thousands, comma
    s = s.replace("−", "-").replace("‏", "").replace("‎", "").strip()
    if not s:
        return None
    if not s[0].isdigit() or not s[-1].isdigit():
        s = _CURRENCY_PREFIX.sub("", s, count=1).strip()
        core = _UNIT_SUFFIX.sub("", s, count=1).strip()
        if core and core != s and core[-1].isdigit():
            s = core
        if not s:
            return None
    negative = False
    if s.startswith("(") and s.endswith(")"):
        negative, s = True, s[1:-1].strip()
    if s.startswith(("-", "+")):
        negative = negative or s[0] == "-"
        s = s[1:].strip()
    if s.endswith("%"):
        s = s[:-1].strip()
    s = re.sub(r"[\s  '’_]", "", s)
    if not s:
        return None
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        if not decimal_comma and _THOUSANDS_COMMA.match(s):
            s = s.replace(",", "")
        elif s.count(",") == 1:
            s = s.replace(",", ".")
        else:
            return None
    elif s.count(".") > 1:
        if _THOUSANDS_DOT.match(s):
            s = s.replace(".", "")
        else:
            return None
    elif decimal_comma and _THOUSANDS_DOT.match(s):
        s = s.replace(".", "")
    if not _PLAIN_NUMBER.match(s):
        return None
    try:
        f = float(s)
    except ValueError:
        return None
    if not math.isfinite(f):
        return None
    return -f if negative else f


def looks_numeric(value: Any, decimal_comma: bool = False) -> bool:
    return parse_number(value, decimal_comma) is not None


# --------------------------------------------------------------------------- text helpers

def decode_bytes(data: bytes) -> tuple[str, str]:
    if data.startswith(b"\xef\xbb\xbf"):
        return data[3:].decode("utf-8", errors="replace"), "utf-8-sig"
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16"), "utf-16"
    try:
        return data.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        pass
    try:
        return data.decode("cp1256"), "windows-1256"
    except UnicodeDecodeError:
        return data.decode("latin-1"), "latin-1"


def _clean_cell(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float):
        if value.is_integer():
            return str(int(value))
        return repr(value)
    if isinstance(value, datetime) and value.time() == datetime.min.time():
        return value.date().isoformat()
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    return re.sub(r"\s+", " ", str(value).replace("﻿", "")).strip()


def _read_rows(text: str, delimiter: str) -> list[list[str]]:
    reader = csv.reader(io.StringIO(text), delimiter=delimiter, quotechar='"', skipinitialspace=True)
    return [[_clean_cell(c) for c in row] for row in reader]


def _score_delimiter(text: str, delimiter: str) -> tuple[float, int]:
    lines = [ln for ln in text.splitlines() if ln.strip()][:50]
    if not lines:
        return 0.0, 0
    rows = _read_rows("\n".join(lines), delimiter)
    counts = [len(r) for r in rows if any(c for c in r)]
    if not counts:
        return 0.0, 0
    modal = max(set(counts), key=counts.count)
    if modal < 2:
        return 0.0, modal
    consistency = counts.count(modal) / len(counts)
    return consistency * (1 + min(modal, 10) / 100), modal


def detect_delimiter(text: str) -> str:
    # Ties go to the earlier candidate: tab and semicolon rarely occur inside values, while a
    # comma may be a decimal mark in semicolon files ("Scratches;1,5").
    best, best_score = ",", 0.0
    for d in ("\t", ";", ",", "|"):
        score, _ = _score_delimiter(text, d)
        if score > best_score + 1e-9:
            best, best_score = d, score
    return best


def _unwrap_whole_line_quotes(rows: list[list[str]], delimiter: str) -> tuple[list[list[str]], bool]:
    """If every row is a single field that itself contains the delimiter, split it again."""
    non_empty = [r for r in rows if any(c for c in r)]
    if not non_empty or any(len(r) != 1 for r in non_empty):
        return rows, False
    if not all(delimiter in r[0] for r in non_empty):
        # try other delimiters on the inner text
        for d in CANDIDATE_DELIMITERS:
            if all(d in r[0] for r in non_empty):
                delimiter = d
                break
        else:
            return rows, False
    inner = "\n".join(r[0] for r in non_empty)
    return _read_rows(inner, delimiter), True


def _normalise_width(rows: list[list[str]], warnings: list[dict[str, Any]]) -> list[list[str]]:
    width = max((len(r) for r in rows), default=0)
    # drop trailing all-empty columns (e.g. "a,b," lines)
    while width > 0 and all((len(r) < width or not r[width - 1]) for r in rows):
        width -= 1
    out, ragged = [], 0
    for r in rows:
        if len(r) != width:
            ragged += 1
        out.append((r + [""] * width)[:width])
    if ragged:
        warnings.append({
            "code": "ragged_rows",
            "message": {
                "en": f"{ragged} row(s) had a different number of fields and were padded or trimmed.",
                "ar": f"احتوى {ragged} صف على عدد مختلف من الحقول، فتمت تسويته بالإكمال أو الاقتطاع.",
            },
        })
    return out


def detect_header(rows: list[list[str]], decimal_comma: bool = False, hint_words: set[str] | None = None) -> bool:
    if not rows:
        return False
    first = rows[0]
    rest = rows[1:]
    if any(c and looks_numeric(c, decimal_comma) for c in first):
        return False
    if hint_words:
        norm = {normalise_label(c) for c in first if c}
        if norm & hint_words:
            return True
    if not rest:
        return True  # a single text-only line is a header with no data
    for col in range(len(first)):
        values = [r[col] for r in rest if col < len(r) and r[col]]
        if values and sum(looks_numeric(v, decimal_comma) for v in values) / len(values) >= 0.5:
            return True
    return True


def normalise_label(value: str) -> str:
    s = unicodedata.normalize("NFKC", value or "").lower().strip()
    s = re.sub(r"[ً-ْـ]", "", s)  # Arabic diacritics + tatweel
    s = s.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ى", "ي").replace("ة", "ه")
    return re.sub(r"[^0-9a-z؀-ۿ]+", "", s)


def _drop_empty_columns(rows: list[list[str]]) -> list[list[str]]:
    """Removes columns that are empty in every row (a table that starts in column C, a blank spacer column)."""
    width = max((len(r) for r in rows), default=0)
    keep = [i for i in range(width) if any(i < len(r) and r[i].strip() for r in rows)]
    if len(keep) == width:
        return rows
    return [[r[i] if i < len(r) else "" for i in keep] for r in rows]


def _filled(row: list[str]) -> set[int]:
    return {i for i, c in enumerate(row) if c.strip()}


def _table_start(rows: list[list[str]], decimal_comma: bool) -> int:
    """Index of the header (or first data) row, skipping report titles and notes written above the table.

    A row starts the table when its filled cells cover the columns that the rows below it use. A one-cell title such
    as "Defect report – January" over a two-column table, or a "Prepared by … / date" line, does not.
    """
    limit = min(len(rows) - 1, 15)
    widths = [len(_filled(r)) for r in rows]
    modal = max(set(widths), key=widths.count)
    if modal <= 1:
        # single-column data: the header is the last text row before the first number
        for i, r in enumerate(rows[: limit + 1]):
            cell = next((c for c in r if c.strip()), "")
            if looks_numeric(cell, decimal_comma):
                return max(i - 1, 0) if i else 0
        return 0
    candidates = []
    for i in range(limit):
        here = _filled(rows[i])
        if len(here) < 2:
            continue
        below = rows[i + 1: i + 6]
        used = {c for c in set().union(*(_filled(r) for r in below)) if sum(c in _filled(r) for r in below) * 2 >= len(below)}
        candidates.append((i, len(used - here), len(here - used)))
    # first row covering every column used below it; failing that, the first one missing a single cell
    # (a blank header over a row-number column) without cells of its own outside the table ("Prepared by … date")
    for i, missing, _ in candidates:
        if not missing:
            # a row of numbers directly under a fully covering row means that row is the real first row
            return 0 if i and all(_filled(rows[j]) <= _filled(rows[i]) and len(_filled(rows[j])) >= 2 for j in range(i)) else i
    for i, missing, extra in candidates:
        if missing == 1 and not extra:
            return i
    return 0


_TOTAL_LABEL = re.compile(r"^(total|totals|grandtotal|subtotal|sum|overall|الاجمالي|اجمالي|الاجماليالعام|المجموع|مجموع|المجموعالكلي|الكلي|المجموعالعام)$")


def _drop_total_rows(rows: list[list[str]], warnings: list[dict[str, Any]]) -> list[list[str]]:
    """Removes "Total" / "الإجمالي" summary rows so they are not counted as one more category or value."""
    out, dropped = [], []
    for r in rows:
        texts = [c for c in r if c.strip() and not looks_numeric(c)]
        if len(texts) == 1 and _TOTAL_LABEL.match(normalise_label(texts[0])) and any(looks_numeric(c) for c in r):
            dropped.append(texts[0])
        else:
            out.append(r)
    if dropped and out:
        warnings.append({"code": "total_rows_removed", "message": {
            "en": f"{len(dropped)} summary row(s) ({', '.join(dropped)}) were left out so they are not counted twice.",
            "ar": f"استُبعد {len(dropped)} صف إجمالي ({'، '.join(dropped)}) حتى لا يُحسب مرتين."}})
        return out
    return rows


def _finalise(rows: list[list[str]], fmt: str, *, delimiter=None, encoding=None, has_header: bool | None,
              decimal_comma=False, hint_words=None, warnings=None) -> ParsedTable:
    warnings = warnings if warnings is not None else []
    rows = [r for r in rows if any(c.strip() for c in r)]
    if not rows:
        raise ParseError("empty_file", "The file has no readable rows.", "الملف لا يحتوي على صفوف يمكن قراءتها.")
    rows = _drop_empty_columns(rows)
    preamble: list[str] = []
    start = _table_start(rows, decimal_comma) if len(rows) > 2 else 0
    if start:
        preamble = [" · ".join(c for c in r if c.strip()) for r in rows[:start]]
        rows = _drop_empty_columns(rows[start:])
        warnings.append({"code": "title_rows_skipped", "message": {
            "en": f"{start} line(s) above the table were skipped as titles or notes: {' | '.join(preamble)}",
            "ar": f"تم تجاوز {start} سطر فوق الجدول لأنها عناوين أو ملاحظات: {' | '.join(preamble)}"}})
    rows = _normalise_width(rows, warnings)
    header = detect_header(rows, decimal_comma, hint_words) if has_header is None else has_header
    if header:
        headers = [h or f"Column {i + 1}" for i, h in enumerate(rows[0])]
        data = rows[1:]
    else:
        headers = [f"Column {i + 1}" for i in range(len(rows[0]))]
        data = rows
    data = _drop_total_rows(data, warnings)
    if header and not data:
        warnings.append({
            "code": "header_only",
            "message": {"en": "Only a header row was found — there are no data rows.",
                        "ar": "لم يُعثر إلا على صف العناوين، ولا توجد صفوف بيانات."},
        })
    table = ParsedTable(headers=headers, rows=data, format=fmt, delimiter=delimiter, encoding=encoding,
                        has_header=header, decimal_comma=decimal_comma, warnings=warnings)
    table.notes = preamble
    return table


_INT_PART = re.compile(r"^[+\-−]?\d+$")
_FRACTION_PART = re.compile(r"^\d+$")


def _decimal_comma_column(rows: list[list[str]]) -> tuple[str, int]:
    """Recognises one column of numbers whose unquoted comma a CSV reader takes as a column separator, so that
    "9,96" becomes two columns ("9" and "96") and is read silently as a wrong number.

    Returns (verdict, n), n being the number of split rows:
    * "decimal": one column of decimal numbers (9,96 = 9.96) — fraction parts not all three digits long, or an
      integer part that a thousands separator cannot have ("0,998");
    * "thousands": one column whose commas are thousands separators (1,200 = 1200) — every fraction part is three
      digits and the file clearly has one column (a one-cell header, or rows without a comma);
    * "ambiguous": every row has the pattern but nothing decides between one column and two;
    * "": the file does not have the pattern.
    """
    filled = [r for r in rows if any(c.strip() for c in r)]
    if len(filled) < 3:
        return "", 0
    header = None
    if len(filled[0]) == 1 and filled[0][0].strip() and not looks_numeric(filled[0][0]):
        header, filled = filled[0], filled[1:]
    split = [(r[0].strip(), r[1].strip()) for r in filled if len(r) == 2]
    single = [r[0].strip() for r in filled if len(r) == 1]
    if len(split) < 3 or len(split) + len(single) != len(filled):
        return "", 0
    if not all(_INT_PART.match(a) and _FRACTION_PART.match(b) for a, b in split):
        return "", 0
    if single and not all(_INT_PART.match(v) for v in single):
        return "", 0
    one_column = header is not None or bool(single)
    lengths = {len(b) for _, b in split}
    digits = [a.lstrip("+-−") for a, _ in split]
    not_thousands = any(d.startswith("0") or len(d) > 3 for d in digits) or any(len(v.lstrip("+-−")) > 3 for v in single)
    if lengths == {3} and not not_thousands:
        return ("thousands", len(split)) if one_column else ("ambiguous", len(split))
    if lengths == {3}:
        return "decimal", len(split)
    leading_zero = any(b.startswith("0") and len(b) > 1 for _, b in split)
    if one_column or leading_zero:
        return "decimal", len(split)
    if len(lengths) == 1 and lengths <= {2}:
        return "ambiguous", len(split)
    return "", 0


def parse_text(text: str, *, has_header: bool | None = None, delimiter: str | None = None,
               hint_words: set[str] | None = None, encoding: str | None = None) -> ParsedTable:
    text = text.replace("﻿", "").replace("\r\n", "\n").replace("\r", "\n")
    if not text.strip():
        raise ParseError("empty_file", "The file is empty.", "الملف فارغ.")
    delim = delimiter or detect_delimiter(text)
    rows = _read_rows(text, delim)
    warnings: list[dict[str, Any]] = []
    rows, unwrapped = _unwrap_whole_line_quotes(rows, delim)
    if unwrapped:
        warnings.append({
            "code": "unwrapped_quotes",
            "message": {"en": "Each line was wrapped in quotes; the fields inside were split into columns.",
                        "ar": "كان كل سطر محاطًا بعلامات اقتباس، فتم فصل الحقول داخله إلى أعمدة."},
        })
    decimal_comma = delim == ";"
    if delim == "," and delimiter is None and not unwrapped:
        verdict, count = _decimal_comma_column(rows)
        if verdict in ("decimal", "thousands"):
            rows = [[",".join(c.strip() for c in r)] if len(r) == 2 else r for r in rows]
        if verdict == "thousands":
            warnings.append({"code": "thousands_comma_column", "message": {
                "en": f"The commas in {count} row(s) were read as thousands separators (for example 1,200 = 1200), because the "
                      "file has one column of numbers and every comma is followed by three digits. If they are decimal commas "
                      "(1,200 = 1.2), write the numbers with a decimal point.",
                "ar": f"قُرئت الفاصلة في {count} صف على أنها فاصل آلاف (مثلًا 1,200 = 1200)، لأن الملف عمود واحد من الأرقام وبعد كل "
                      "فاصلة ثلاثة أرقام. إذا كانت فاصلة عشرية (1,200 = 1.2) فاكتب الأرقام بنقطة عشرية."}})
        elif verdict == "decimal":
            decimal_comma = True
            warnings.append({"code": "decimal_comma_column", "message": {
                "en": f"The commas in {count} row(s) were read as decimal separators (for example 9,96 = 9.96), because the "
                      "file has one column of numbers. If the comma separates two columns, give each column a name in the "
                      "header row or use semicolons between columns.",
                "ar": f"قُرئت الفاصلة في {count} صف على أنها فاصلة عشرية (مثلًا 9,96 = 9.96)، لأن الملف عمود واحد من الأرقام. "
                      "إذا كانت الفاصلة تفصل بين عمودين فاكتب اسمًا لكل عمود في صف العناوين أو استخدم الفاصلة المنقوطة بين الأعمدة."}})
        elif verdict == "ambiguous":
            warnings.append({"code": "ambiguous_decimal_comma", "message": {
                "en": f"Every row has exactly one comma ({count} rows). If these are decimal numbers such as 9,96, the file "
                      "was read as two columns of whole numbers and the results will be wrong: write the numbers with a "
                      "decimal point, put them in quotes, or add a header row with one column name.",
                "ar": f"في كل صف فاصلة واحدة فقط ({count} صف). إذا كانت هذه أرقامًا عشرية مثل 9,96 فقد قُرئ الملف كعمودين من "
                      "الأعداد الصحيحة وستكون النتائج خاطئة: اكتب الأرقام بنقطة عشرية، أو ضعها بين علامتي اقتباس، أو أضف صف عناوين باسم عمود واحد."}})
    return _finalise(rows, "tsv" if delim == "\t" else "csv", delimiter=delim, encoding=encoding,
                     has_header=has_header, decimal_comma=decimal_comma, hint_words=hint_words, warnings=warnings)


def parse_json(data: bytes, *, has_header: bool | None = None, hint_words=None) -> ParsedTable:
    text, encoding = decode_bytes(data)
    try:
        obj = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ParseError("invalid_json", f"The JSON file could not be read (line {exc.lineno}).",
                         f"تعذّرت قراءة ملف JSON (السطر {exc.lineno}).") from exc
    if isinstance(obj, dict):
        if isinstance(obj.get("columns"), list) and isinstance(obj.get("data"), list):
            rows = [[_clean_cell(c) for c in obj["columns"]]] + [[_clean_cell(c) for c in r] for r in obj["data"] if isinstance(r, list)]
            return _finalise(rows, "json", encoding=encoding, has_header=True)
        for key in ("rows", "data", "records", "items"):
            if isinstance(obj.get(key), list):
                obj = obj[key]
                break
        else:
            raise ParseError("invalid_json_shape", "JSON must be a list of records or {\"rows\": [...]}.",
                             "يجب أن يكون ملف JSON قائمة سجلات أو {\"rows\": [...]}.")
    if not isinstance(obj, list) or not obj:
        raise ParseError("empty_file", "The JSON file has no records.", "ملف JSON لا يحتوي على سجلات.")
    if all(isinstance(r, dict) for r in obj):
        keys: list[str] = []
        for r in obj:
            for k in r:
                if k not in keys:
                    keys.append(k)
        rows = [[_clean_cell(k) for k in keys]] + [[_clean_cell(r.get(k)) for k in keys] for r in obj]
        return _finalise(rows, "json", encoding=encoding, has_header=True)
    if all(isinstance(r, list) for r in obj):
        rows = [[_clean_cell(c) for c in r] for r in obj]
        return _finalise(rows, "json", encoding=encoding, has_header=has_header, hint_words=hint_words)
    raise ParseError("invalid_json_shape", "JSON records must all be objects or all be lists.",
                     "يجب أن تكون جميع سجلات JSON كائنات أو جميعها قوائم.")


_NOTE_SHEET = re.compile(
    r"read\s*_?me|instruction|notes?$|about|info|cover|legend|description|guide|help|overview|introduction|"
    r"تعليمات|اقرأني|اقراني|ملاحظات|معلومات|وصف|إرشادات|ارشادات|دليل|مقدمة|نظرة عامة", re.I)


def numeric_columns(table: ParsedTable) -> list[bool]:
    """Per column: True when at least 80% of its non-empty cells (and at least 2) are numbers."""
    flags = []
    for i in range(len(table.headers)):
        values = [r[i] for r in table.rows if i < len(r) and r[i].strip()]
        nums = sum(looks_numeric(v, table.decimal_comma) for v in values)
        flags.append(nums >= 2 and nums / max(len(values), 1) >= 0.8)
    return flags


def sheet_kind(name: str, table: ParsedTable) -> str:
    """data: has numeric columns · text: a list/table of words (ideas, steps) · notes: descriptive sheet such as "Read Me"."""
    if _NOTE_SHEET.search(name.strip()):
        return "notes"
    if any(numeric_columns(table)):
        return "data"
    cells = [c for r in table.rows for c in r if c.strip()]
    if len(table.headers) <= 2 and cells and sum(len(c) for c in cells) / len(cells) > 40:
        return "notes"
    return "text"


def _notes_lines(rows: list[list[str]], limit: int = 60) -> list[str]:
    lines = []
    for r in rows:
        cells = [c.strip() for c in r if c and c.strip()]
        if not cells:
            continue
        lines.append(f"{cells[0]}: {' · '.join(cells[1:])}" if len(cells) > 1 else cells[0])
        if len(lines) >= limit:
            break
    return lines


def parse_xlsx(data: bytes, *, has_header: bool | None = None, hint_words=None, sheet: str | None = None,
               scorer: Callable[[ParsedTable, str], float] | None = None) -> ParsedTable:
    """Reads every worksheet, classifies it, and returns the sheet to analyse.

    ``sheet`` forces a worksheet by name. Otherwise ``scorer(table, kind)`` (supplied for the chosen tool) ranks the
    sheets; without a scorer the sheet with the most numeric data wins. Descriptive sheets ("Read Me", instructions)
    are never chosen while a data or text sheet exists; their text is returned in ``notes`` as context.
    """
    from openpyxl import load_workbook

    if not data.startswith(b"PK"):
        raise ParseError("invalid_xlsx", "This file is not a valid Excel workbook.", "هذا الملف ليس مصنف Excel صالحًا.")
    try:
        wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    except Exception as exc:  # openpyxl raises many types
        raise ParseError("invalid_xlsx", "The Excel workbook could not be opened.", "تعذّر فتح مصنف Excel.") from exc
    parsed: list[tuple[str, ParsedTable, str]] = []
    info: list[dict[str, Any]] = []
    notes: list[str] = []
    try:
        for ws in wb.worksheets:
            raw = [[_clean_cell(c) for c in row] for row in ws.iter_rows(values_only=True)]
            if not any(any(c for c in r) for r in raw):
                info.append({"name": ws.title, "kind": "empty", "rows": 0, "columns": 0, "numeric_columns": 0})
                continue
            table = _finalise(raw, "xlsx", has_header=has_header, hint_words=hint_words)
            kind = sheet_kind(ws.title, table)
            info.append({"name": ws.title, "kind": kind, "rows": len(table.rows), "columns": len(table.headers),
                         "numeric_columns": sum(numeric_columns(table)), "headers": table.headers[:12]})
            if kind == "notes":
                notes += [f"[{ws.title}] {line}" for line in _notes_lines(raw)]
            parsed.append((ws.title, table, kind))
    finally:
        wb.close()
    if not parsed:
        raise ParseError("empty_file", "The workbook has no data.", "المصنف لا يحتوي على بيانات.")
    if sheet:
        match = [p for p in parsed if p[0].strip().casefold() == sheet.strip().casefold()]
        if not match:
            names = ", ".join(p[0] for p in parsed)
            raise ParseError("unknown_sheet", f"There is no sheet called \"{sheet}\". Sheets in this file: {names}.",
                             f"لا توجد ورقة باسم \"{sheet}\". أوراق هذا الملف: {names}.")
        name, table, kind = match[0]
    else:
        def rank(p: tuple[str, ParsedTable, str]) -> tuple[float, float, int]:
            base = {"data": 2.0, "text": 1.0, "notes": -10.0}[p[2]]
            fit = scorer(p[1], p[2]) if scorer else sum(numeric_columns(p[1])) * 0.5
            return (base + fit, len(p[1].rows), -parsed.index(p))
        name, table, kind = max(parsed, key=rank)
    table.sheet, table.sheets, table.notes = name, info, [f"[{name}] {line}" for line in table.notes] + notes
    if len(parsed) > 1:
        others = [p[0] for p in parsed if p[0] != name]
        kept = [p[0] for p in parsed if p[2] == "notes" and p[0] != name]
        en = f"Using sheet \"{name}\". Other sheets: {', '.join(others)}."
        ar = f"تُستخدم الورقة \"{name}\". الأوراق الأخرى: {'، '.join(others)}."
        if kept:
            en += f" Descriptive sheets ({', '.join(kept)}) are kept as context, not calculated."
            ar += f" الأوراق الوصفية ({'، '.join(kept)}) محفوظة كسياق ولا تدخل في الحساب."
        table.warnings.insert(0, {"code": "sheet_used", "message": {"en": en, "ar": ar}})
    if kind == "notes":
        table.warnings.insert(0, {"code": "descriptive_sheet", "message": {
            "en": f"Sheet \"{name}\" looks like descriptions (e.g. a Read Me), not data.",
            "ar": f"تبدو الورقة \"{name}\" نصوصًا وصفية (مثل صفحة تعليمات) وليست بيانات."}})
    return table


def parse_upload(filename: str, data: bytes, *, has_header: bool | None = None, hint_words: set[str] | None = None,
                 sheet: str | None = None, scorer: Callable[[ParsedTable, str], float] | None = None) -> ParsedTable:
    name = (filename or "").lower()
    if not data:
        raise ParseError("empty_file", "The file is empty.", "الملف فارغ.")
    if name.endswith(".xlsx"):
        return parse_xlsx(data, has_header=has_header, hint_words=hint_words, sheet=sheet, scorer=scorer)
    if name.endswith(".json"):
        return parse_json(data, has_header=has_header, hint_words=hint_words)
    text, encoding = decode_bytes(data)
    delimiter = "\t" if name.endswith(".tsv") else None
    return parse_text(text, has_header=has_header, delimiter=delimiter, hint_words=hint_words, encoding=encoding)
