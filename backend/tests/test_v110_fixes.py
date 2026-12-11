"""Regression tests for the defects D1-D9 found by black-box verification of version 1.0.0 (December 2026).

Run from the repository root:  python backend/tests/test_v110_fixes.py
Needs numpy, scipy and openpyxl only (no web framework or database)."""
import sys, statistics, re
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.services.parser import parse_text, parse_number
from app.services.mapping import suggest_mapping, check_mapping, apply_mapping
from app.engine.registry import SPECS
from app.engine.base import coerce_rows, coerce_params, fmt, num, pval, r6

from app.engine.base import ValidationFailed


class harness:  # runs one engine the way services/runner.run_rows does, without the web layer
    @staticmethod
    def run(slug, rows=None, params=None, decimal_comma=False):
        spec = SPECS[slug]
        rows = spec.example_rows if rows is None else rows
        params = spec.example_params if params is None else params
        clean, errors = coerce_rows(spec, rows, decimal_comma)
        prm, perr = coerce_params(spec, params)
        if errors or perr:
            return {"status": "failed_validation", "errors": errors + perr}
        try:
            return spec.run(clean, prm, {}).to_dict()
        except ValidationFailed as e:
            return {"status": "failed_validation", "errors": e.errors}


ok = fail = 0
def check(name, cond, detail=""):
    global ok, fail
    if cond: ok += 1; print("PASS", name)
    else: fail += 1; print("FAIL", name, detail)

def pipeline(slug, text, params=None):
    t = parse_text(text, hint_words=set().union(*(c.match_words() for c in SPECS[slug].columns)))
    spec = SPECS[slug]
    m = suggest_mapping(spec, t)
    col_err = check_mapping(spec, t, m)
    rows = apply_mapping(spec, t, m)
    clean, errs = coerce_rows(spec, rows, t.decimal_comma)
    return t, m, col_err, clean, errs

# ---------------- D1: unquoted decimal comma, one column
vals = ["9,96", "10,05", "9,98", "10,02", "9,99", "9,99"]
text = "Diameter\n" + "\n".join(vals) + "\n"
t, m, ce, clean, errs = pipeline("histogram", text)
x = [r["value"] for r in clean]
check("D1 merged into one column", t.headers == ["Diameter"] and len(t.rows) == 6, (t.headers, t.rows[:3]))
check("D1 mean 9.998333", abs(statistics.mean(x) - 9.998333333) < 1e-6, x)
check("D1 warns about decimal comma", any(w["code"] == "decimal_comma_column" for w in t.warnings), t.warnings)
check("D1 no title-skip note", not any(w["code"] == "title_rows_skipped" for w in t.warnings), t.warnings)
# same values, no header, leading zero present -> merged
t2 = parse_text("\n".join(vals) + "\n")
check("D1 no header but leading zero -> merged", len(t2.headers) == 1 and t2.decimal_comma, (t2.headers, t2.rows[:2]))
# 1,005 must be 1.005 inside a decimal-comma column, not 1005
t3, *_ , clean3, _ = pipeline("histogram", "Value\n1,005\n1,010\n0,998\n1,002\n1,000\n")
check("D1 three-digit fractions are decimals", abs(clean3[0]["value"] - 1.005) < 1e-12, clean3[:2])
# ambiguous: no header, all 2-digit fractions, no leading zeros -> warning, not merged
t4 = parse_text("9,96\n10,15\n9,98\n10,22\n")
check("D1 ambiguous file is flagged", any(w["code"] == "ambiguous_decimal_comma" for w in t4.warnings) and len(t4.headers) == 2, t4.warnings)
# unaffected files
t5 = parse_text("Defect,Count\nScratch,130\nDent,85\nCrack,40\n")
check("D1 normal two-column CSV untouched", t5.headers == ["Defect", "Count"] and not t5.decimal_comma and not t5.warnings, (t5.headers, t5.warnings))
t6 = parse_text("x,y\n1,2\n3,4\n5,6\n7,8\n")
check("D1 x,y with header untouched", t6.headers == ["x", "y"] and not t6.warnings, t6.warnings)
t7 = parse_text('Diameter\n"9,96"\n"10,05"\n"9,98"\n')
check("D1 quoted decimals still read", t7.headers == ["Diameter"] and parse_number(t7.rows[0][0]) == 9.96, t7.rows)
t8 = parse_text("Value;Group\n9,96;A\n10,05;B\n9,98;A\n")
check("D1 semicolon file untouched", t8.delimiter == ";" and t8.decimal_comma and len(t8.headers) == 2, t8.headers)
t9, *_, clean9, _ = pipeline("histogram", "Value\n1,200\n1,350\n980\n1,100\n")
check("D1 thousands separators read as thousands", [r["value"] for r in clean9] == [1200, 1350, 980, 1100] and any(w["code"] == "thousands_comma_column" for w in t9.warnings), (clean9, t9.warnings))

# ---------------- D8: one text cell among numbers
text8 = "Defect,Count\nScratch,130\nDent,85\nCrack,unknown\nChip,40\n"
t, m, ce, clean, errs = pipeline("pareto", text8)
check("D8 no 'text only' column error", not any(e["code"] == "no_numeric_data" for e in ce), ce)
check("D8 names the bad cell", any(e.get("row") == 3 and "unknown" in e["message"]["en"] for e in errs), errs)
text8b = "Defect,Count\nScratch,a\nDent,b\nCrack,c\n"
t, m, ce, clean, errs = pipeline("pareto", text8b)
check("D8 genuinely text-only file still rejected", any(e["code"] == "no_numeric_data" for e in ce), ce)

# ---------------- D4: outlier named with its row
rows = [{"value": v} for v in [10.0 + 0.01 * (i % 7) for i in range(30)]]
rows.insert(17, {"value": 1e12})
r = harness.run("process-capability", rows, {"lsl": 9.9, "usl": 10.2})
w = [x for x in r.get("warnings", []) if x["code"] == "possible_outliers"]
check("D4 capability flags the outlier row", w and "row 18" in w[0]["message"]["en"], r.get("warnings"))
r = harness.run("histogram", rows, {})
check("D4 histogram flags the outlier row", any(x["code"] == "possible_outliers" for x in r.get("warnings", [])), r.get("warnings"))
r = harness.run("process-capability", rows[:17] + rows[18:], {"lsl": 9.9, "usl": 10.2})
check("D4 no warning without an outlier", not any(x["code"] == "possible_outliers" for x in r.get("warnings", [])), r.get("warnings"))

# ---------------- D6 / D7: small numbers and text formatting
check("D6 r6 keeps tiny values", r6(2.30677e-08) == 2.30677e-08 and r6(0.1234567) == 0.123457 and r6(5) == 5)
check("D7 fmt(0.4, 0) is not empty", fmt(0.4, 0) == "0" and fmt(12.0, 0) == "12" and fmt(0.25) == "0.25", (fmt(0.4, 0),))
check("D7 num avoids 1e+07", num(1e7) == "10,000,000" and num(12345.678) == "12,346" and num(0.000023) == "2.3 × 10⁻⁵", (num(1e7), num(12345.678), num(0.000023)))
check("D7 pval", pval(2.3e-8) == "< 0.001" and pval(0.0123) == "= 0.012")
# capability with PPM < 1 must print a number in the sentence
rows_ppm = [{"value": 10 + 0.01 * ((i * 7) % 11 - 5)} for i in range(50)]
r = harness.run("process-capability", rows_ppm, {"lsl": 9.0, "usl": 11.0})
sent = [i["text"]["en"] for i in r["insights"] if "PPM expected" in i["text"]["en"]]
check("D7 PPM sentence below 1 PPM", sent and "fewer than 1 PPM" in sent[0], sent)
r = harness.run("process-capability", rows_ppm, {"lsl": 9.97, "usl": 10.05})
sent = [i["text"]["en"] for i in r["insights"] if "PPM expected" in i["text"]["en"]]
check("D7 PPM sentence above 1 PPM has a number", sent and re.search(r"about [0-9][0-9,.]* PPM", sent[0]), sent)

# ---------------- D3 / D9 covered by compare.py (MTBF 150.125, AOQL 1.45718)
r = harness.run("tpm-metrics")
m = {x["key"]: x["value"] for x in r["metrics"]}
check("D3 A×P×Q equals OEE", abs(m["availability_pct"] * m["performance_pct"] * m["quality_pct"] / 1e4 - m["oee_pct"]) < 1e-4, m)
check("D3 fleet MTBF pooled", abs(m["mtbf_min"] - 150.125) < 1e-9, m)
r = harness.run("acceptance-sampling", [], {"sample_size": 125, "acceptance_number": 3})
m = {x["key"]: x["value"] for x in r["metrics"]}
from scipy import stats, optimize
o = optimize.minimize_scalar(lambda p: -p * stats.binom.cdf(3, 125, p), bounds=(0.001, 0.1), method="bounded", options={"xatol": 1e-12})
check("D9 AOQL exact", abs(m["aoql"] - round(-o.fun * 100, 6)) < 2e-6, (m["aoql"], -o.fun * 100))

print(f"\n{ok} passed, {fail} failed")
sys.exit(1 if fail else 0)
