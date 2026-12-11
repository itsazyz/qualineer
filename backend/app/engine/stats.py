"""Statistical tools: histogram (7), scatter (8), box plot (9), capability (10), DOE (11),
hypothesis testing (12), regression (13), ANOVA (14), acceptance sampling (16)."""
from __future__ import annotations

import itertools
import math
from collections import OrderedDict

import numpy as np
from scipy import stats as st

from . import figures as F
from .base import Field, L, Result, ToolSpec, ValidationFailed, err, fail, flag_outliers, fmt, num, opt, pct, pval, r6
from .spc import D2, VALUE

GROUP = Field("group", L("Group", "المجموعة"), "string", required=False,
              aliases=["factor", "machine", "shift", "line", "supplier", "operator", "treatment", "الآلة", "الوردية", "الخط", "المورد", "العامل", "المعالجة"])


def _values(rows: list[dict], key: str = "value") -> np.ndarray:
    return np.array([r[key] for r in rows], dtype=float)


def _require_variation(x: np.ndarray, label: L) -> None:
    if len(x) and float(np.ptp(x)) == 0:
        fail("no_variation", f"All values of \"{label['en']}\" are identical — there is no variation to analyse.",
             f"جميع قيم \"{label['ar']}\" متطابقة، فلا يوجد تباين لتحليله.")


def _describe(res: Result, x: np.ndarray) -> dict:
    d = {"n": int(len(x)), "mean": float(np.mean(x)), "median": float(np.median(x)), "std": float(np.std(x, ddof=1)),
         "min": float(np.min(x)), "max": float(np.max(x))}
    res.metric("n", L("Values", "عدد القيم"), d["n"])
    res.metric("mean", L("Mean", "المتوسط"), d["mean"], digits=4)
    res.metric("median", L("Median", "الوسيط"), d["median"], digits=4)
    res.metric("std", L("Standard deviation", "الانحراف المعياري"), d["std"], digits=4)
    res.metric("min", L("Minimum", "أصغر قيمة"), d["min"], digits=4)
    res.metric("max", L("Maximum", "أكبر قيمة"), d["max"], digits=4)
    return d


def _normality(x: np.ndarray) -> float | None:
    if 3 <= len(x) <= 5000:
        return float(st.shapiro(x).pvalue)
    return None


def _hist_bars(x: np.ndarray, bins: int | None):
    edges = np.histogram_bin_edges(x, bins=bins if bins else "auto")
    if len(edges) > 61:
        edges = np.histogram_bin_edges(x, bins=60)
    counts, edges = np.histogram(x, bins=edges)
    centers = (edges[:-1] + edges[1:]) / 2
    return counts, edges, centers


def _normal_curve(x: np.ndarray, edges: np.ndarray, mean: float, sd: float, lo=None, hi=None):
    a = min(edges[0], lo if lo is not None else edges[0])
    b = max(edges[-1], hi if hi is not None else edges[-1])
    grid = np.linspace(a, b, 120)
    width = edges[1] - edges[0]
    return grid, st.norm.pdf(grid, mean, sd) * len(x) * width


# --------------------------------------------------------------------------- histogram

def run_histogram(rows, params, ctx) -> Result:
    x = _values(rows)
    if len(x) < 5:
        fail("too_few_values", "A histogram needs at least 5 values (30 or more is better).", "يحتاج المدرج التكراري إلى 5 قيم على الأقل (ويُفضّل 30 فأكثر).")
    _require_variation(x, VALUE.label)
    res = Result()
    d = _describe(res, x)
    flag_outliers(res, rows, "value", VALUE.label)
    skew, kurt = float(st.skew(x, bias=False)) if len(x) > 2 else 0.0, float(st.kurtosis(x, bias=False)) if len(x) > 3 else 0.0
    res.metric("skewness", L("Skewness", "الالتواء"), skew, digits=3)
    res.metric("kurtosis", L("Excess kurtosis", "التفرطح الزائد"), kurt, digits=3)
    p = _normality(x)
    if p is not None:
        res.metric("normality_p", L("Normality test p-value (Shapiro-Wilk)", "القيمة الاحتمالية لاختبار الطبيعية (شابيرو-ويلك)"), p, digits=4)
    lsl, usl = params.get("lsl"), params.get("usl")
    counts, edges, centers = _hist_bars(x, params.get("bins"))
    res.table("bins", L("Frequency table", "جدول التكرار"), [
        ("from", L("From", "من")), ("to", L("To", "إلى")), ("count", L("Count", "العدد")), ("pct", L("Share %", "النسبة %")),
    ], [{"from": r6(float(edges[i])), "to": r6(float(edges[i + 1])), "count": int(c), "pct": round(c / len(x) * 100, 2)} for i, c in enumerate(counts)])

    def build(lang):
        gx, gy = _normal_curve(x, edges, d["mean"], d["std"])
        data = [F.bar(centers, counts, F.tr(lang, "Count", "العدد"), F.ACCENT_SOFT), F.line(gx, gy, F.tr(lang, "Normal fit", "التوزيع الطبيعي المطابق"), F.INK, mode="lines")]
        lay = F.layout(F.tr(lang, "Value", "القيمة"), F.tr(lang, "Count", "العدد"), height=360)
        lay["bargap"] = 0.02
        lines = [F.vline(d["mean"], F.ACCENT, F.tr(lang, "Mean", "المتوسط"), dash="dot")]
        if lsl is not None:
            lines.append(F.vline(lsl, F.DANGER, "LSL"))
        if usl is not None:
            lines.append(F.vline(usl, F.DANGER, "USL"))
        return F.figure(data, F.with_lines(lay, *lines))

    res.chart("histogram", L("Histogram", "المدرج التكراري"), build)
    if abs(skew) > 1:
        res.insight("warning", f"The distribution is clearly skewed {'right' if skew > 0 else 'left'} (skewness {skew:.2f}).",
                    f"التوزيع ملتوٍ بوضوح نحو {'اليمين (الذيل الموجب)' if skew > 0 else 'اليسار (الذيل السالب)'} (الالتواء {skew:.2f}).", key="skew")
    if p is not None:
        if p < 0.05:
            res.insight("warning", f"The data does not look normal (p {pval(p)}). Check for mixed streams, outliers or a naturally skewed process.",
                        f"لا تبدو البيانات طبيعية التوزيع (p {pval(p)}). تحقّق من خلط المصادر أو القيم الشاذة أو طبيعة العملية الملتوية.", key="normality")
        else:
            res.insight("positive", f"No evidence against normality (p {pval(p)}).", f"لا يوجد دليل على عدم طبيعية التوزيع (p {pval(p)}).", key="normality")
    if lsl is not None or usl is not None:
        out = int(np.sum(x < lsl)) if lsl is not None else 0
        out += int(np.sum(x > usl)) if usl is not None else 0
        res.insight("critical" if out else "positive", f"{out} of {len(x)} values ({pct(out / len(x) * 100)}) are outside the specification.",
                    f"{out} من أصل {len(x)} قيمة ({pct(out / len(x) * 100)}) خارج حدود المواصفة.", key="out_of_spec")
    if len(x) < 30:
        res.insight("info", "Fewer than 30 values: the shape of the histogram is not yet reliable.", "أقل من 30 قيمة: شكل المدرج التكراري غير موثوق بعد.", key="few")
    return res


# --------------------------------------------------------------------------- capability

def run_capability(rows, params, ctx) -> Result:
    lsl, usl, target = params.get("lsl"), params.get("usl"), params.get("target")
    if lsl is None and usl is None:
        fail("spec_required", "Enter at least one specification limit (LSL or USL).", "أدخل حد مواصفة واحدًا على الأقل (الحد الأدنى أو الأعلى).", column="usl")
    if lsl is not None and usl is not None and lsl >= usl:
        fail("spec_order", "The lower specification limit must be below the upper limit.", "يجب أن يكون حد المواصفة الأدنى أقل من الأعلى.", column="lsl")
    x = _values(rows)
    if len(x) < 10:
        fail("too_few_values", "A capability study needs at least 10 values (100 or more is recommended).", "تحتاج دراسة القدرة إلى 10 قيم على الأقل (ويوصى بـ 100 فأكثر).")
    _require_variation(x, VALUE.label)
    mean, s_overall = float(np.mean(x)), float(np.std(x, ddof=1))
    subgroups: OrderedDict[str, list[float]] = OrderedDict()
    for r in rows:
        if r.get("subgroup"):
            subgroups.setdefault(str(r["subgroup"]), []).append(r["value"])
    sizes = {len(g) for g in subgroups.values()}
    if subgroups and len(sizes) == 1 and 2 <= next(iter(sizes)) <= 25 and len(subgroups) >= 2:
        n = next(iter(sizes))
        s_within = float(np.mean([max(g) - min(g) for g in subgroups.values()])) / D2[n]
        method = L(f"R̄/d2 (subgroups of {n})", f"R̄/d2 (مجموعات من {n})")
    else:
        mr = np.abs(np.diff(x))
        s_within = float(np.mean(mr)) / D2[2]
        method = L("Moving range (MR̄/1.128)", "المدى المتحرك (MR̄/1.128)")
    if s_within <= 0:
        s_within = s_overall

    def idx(sigma):
        cp = (usl - lsl) / (6 * sigma) if lsl is not None and usl is not None else None
        cpu = (usl - mean) / (3 * sigma) if usl is not None else None
        cpl = (mean - lsl) / (3 * sigma) if lsl is not None else None
        k = min(v for v in (cpu, cpl) if v is not None)
        return cp, cpu, cpl, k

    cp, cpu, cpl, cpk = idx(s_within)
    pp, ppu, ppl, ppk = idx(s_overall)

    def ppm(sigma):
        below = st.norm.cdf((lsl - mean) / sigma) if lsl is not None else 0.0
        above = st.norm.sf((usl - mean) / sigma) if usl is not None else 0.0
        return (below + above) * 1e6

    observed = (int(np.sum(x < lsl)) if lsl is not None else 0) + (int(np.sum(x > usl)) if usl is not None else 0)
    res = Result()
    flag_outliers(res, rows, "value", VALUE.label)
    res.metric("n", L("Values", "عدد القيم"), len(x))
    res.metric("mean", L("Mean", "المتوسط"), mean, digits=4)
    res.metric("sigma_within", L("Sigma (within)", "سيجما (داخلية)"), s_within, digits=4)
    res.metric("sigma_overall", L("Sigma (overall)", "سيجما (كلية)"), s_overall, digits=4)
    if cp is not None:
        res.metric("cp", L("Cp", "Cp"), cp, digits=2)
    res.metric("cpk", L("Cpk", "Cpk"), cpk, digits=2)
    if pp is not None:
        res.metric("pp", L("Pp", "Pp"), pp, digits=2)
    res.metric("ppk", L("Ppk", "Ppk"), ppk, digits=2)
    if target is not None and lsl is not None and usl is not None:
        cpm = (usl - lsl) / (6 * math.sqrt(s_overall ** 2 + (mean - target) ** 2))
        res.metric("cpm", L("Cpm (Taguchi)", "Cpm (تاغوتشي)"), cpm, digits=2)
    res.metric("ppm_within", L("Expected PPM out of spec (within)", "الأجزاء المتوقعة خارج المواصفة لكل مليون (داخلي)"), ppm(s_within), digits=0)
    res.metric("ppm_overall", L("Expected PPM out of spec (overall)", "الأجزاء المتوقعة خارج المواصفة لكل مليون (كلي)"), ppm(s_overall), digits=0)
    res.metric("ppm_observed", L("Observed PPM out of spec", "الأجزاء الفعلية خارج المواصفة لكل مليون"), observed / len(x) * 1e6, digits=0)
    res.table("indices", L("Capability indices", "مؤشرات القدرة"), [
        ("index", L("Index", "المؤشر")), ("within", L("Within (short-term)", "داخلي (قصير المدى)")), ("overall", L("Overall (long-term)", "كلي (طويل المدى)")),
    ], [{"index": "Cp / Pp", "within": None if cp is None else round(cp, 3), "overall": None if pp is None else round(pp, 3)},
        {"index": "CPU / PPU", "within": None if cpu is None else round(cpu, 3), "overall": None if ppu is None else round(ppu, 3)},
        {"index": "CPL / PPL", "within": None if cpl is None else round(cpl, 3), "overall": None if ppl is None else round(ppl, 3)},
        {"index": "Cpk / Ppk", "within": round(cpk, 3), "overall": round(ppk, 3)},
        {"index": L("Sigma method", "طريقة سيجما"), "within": method, "overall": L("Sample standard deviation", "الانحراف المعياري للعينة")}])
    counts, edges, centers = _hist_bars(x, None)

    def build(lang):
        gx, gy = _normal_curve(x, edges, mean, s_within, lsl, usl)
        ox, oy = _normal_curve(x, edges, mean, s_overall, lsl, usl)
        data = [F.bar(centers, counts, F.tr(lang, "Count", "العدد"), F.ACCENT_SOFT),
                F.line(gx, gy, F.tr(lang, "Within", "داخلي"), F.ACCENT, mode="lines"),
                F.line(ox, oy, F.tr(lang, "Overall", "كلي"), F.INK, mode="lines", dash="dash")]
        lay = F.layout(F.tr(lang, "Value", "القيمة"), F.tr(lang, "Count", "العدد"), height=380)
        lay["bargap"] = 0.02
        lines = []
        if lsl is not None:
            lines.append(F.vline(lsl, F.DANGER, "LSL", dash="solid"))
        if usl is not None:
            lines.append(F.vline(usl, F.DANGER, "USL", dash="solid"))
        if target is not None:
            lines.append(F.vline(target, F.INFO, F.tr(lang, "Target", "الهدف"), dash="dot"))
        return F.figure(data, F.with_lines(lay, *lines))

    res.chart("capability", L("Capability histogram", "مدرج القدرة"), build)
    verdict = ("positive", "capable (Cpk ≥ 1.33)", "قادرة (Cpk ≥ 1.33)") if cpk >= 1.33 else \
        ("warning", "marginal (1.00 ≤ Cpk < 1.33)", "حدّية (1.00 ≤ Cpk < 1.33)") if cpk >= 1.0 else \
        ("critical", "not capable (Cpk < 1.00)", "غير قادرة (Cpk < 1.00)")
    ppm_w = ppm(s_within)
    ppm_en = "fewer than 1 PPM" if ppm_w < 1 else f"about {num(ppm_w, 3)} PPM"
    ppm_ar = "أقل من جزء واحد في المليون" if ppm_w < 1 else f"نحو {num(ppm_w, 3)} جزء في المليون"
    res.insight(verdict[0], f"The process is {verdict[1]}: Cpk = {cpk:.2f}, {ppm_en} expected out of spec.",
                f"العملية {verdict[2]}: Cpk = {cpk:.2f}، أي {ppm_ar} متوقع خارج المواصفة.", key="verdict")
    if cp is not None and cp - cpk > 0.25:
        res.insight("warning", f"Cp ({cp:.2f}) is well above Cpk ({cpk:.2f}): the process is off-centre. Re-centring alone would improve capability.",
                    f"قيمة Cp ({cp:.2f}) أعلى بوضوح من Cpk ({cpk:.2f})؛ العملية غير متمركزة، وإعادة التمركز وحدها تحسّن القدرة.", key="centering")
    if s_overall > 1.3 * s_within:
        res.insight("warning", "Overall variation is much larger than within variation — the process drifts between subgroups. Check stability with a control chart.",
                    "التباين الكلي أكبر بكثير من التباين الداخلي؛ العملية تنجرف بين المجموعات. تحقّق من الاستقرار بمخطط تحكم.", key="drift")
    p = _normality(x)
    if p is not None and p < 0.05:
        res.insight("warning", f"Data is not normal (p {pval(p)}); normal-based PPM estimates may be misleading.",
                    f"البيانات غير طبيعية التوزيع (p {pval(p)})؛ قد تكون تقديرات الأجزاء في المليون المعتمدة على التوزيع الطبيعي مضللة.", key="normality")
    if len(x) < 30:
        res.insight("info", "Fewer than 30 values: capability indices have wide uncertainty.", "أقل من 30 قيمة: مؤشرات القدرة ذات عدم يقين كبير.", key="few")
    return res


# --------------------------------------------------------------------------- scatter & regression

XY = [Field("x", L("X (input / factor)", "X (المتغير المستقل)"), "number", aliases=["input", "factor", "cause", "temperature", "speed", "المدخل", "العامل", "الحرارة", "السرعة"]),
      Field("y", L("Y (output / result)", "Y (المتغير التابع)"), "number", aliases=["output", "result", "response", "effect", "النتيجة", "المخرج", "الاستجابة"])]


def _xy(rows):
    x, y = _values(rows, "x"), _values(rows, "y")
    if len(x) < 3:
        fail("too_few_pairs", "At least 3 (x, y) pairs are needed.", "يلزم 3 أزواج (x, y) على الأقل.")
    _require_variation(x, XY[0].label)
    _require_variation(y, XY[1].label)
    return x, y


def _strength(r: float) -> tuple[str, str]:
    a = abs(r)
    if a >= 0.8:
        return "very strong", "قوية جدًا"
    if a >= 0.6:
        return "strong", "قوية"
    if a >= 0.4:
        return "moderate", "متوسطة"
    if a >= 0.2:
        return "weak", "ضعيفة"
    return "negligible", "ضئيلة"


def run_scatter(rows, params, ctx) -> Result:
    x, y = _xy(rows)
    pr = st.pearsonr(x, y)
    sr = st.spearmanr(x, y)
    lr = st.linregress(x, y)
    res = Result()
    res.metric("n", L("Pairs", "الأزواج"), len(x))
    res.metric("pearson_r", L("Correlation (Pearson r)", "معامل الارتباط (بيرسون r)"), float(pr.statistic), digits=3)
    res.metric("r_squared", L("R²", "معامل التحديد R²"), float(lr.rvalue ** 2), digits=3)
    res.metric("p_value", L("p-value", "القيمة الاحتمالية"), float(pr.pvalue), digits=4)
    res.metric("spearman_rho", L("Rank correlation (Spearman ρ)", "ارتباط الرتب (سبيرمان ρ)"), float(sr.statistic), digits=3)
    res.metric("slope", L("Slope", "الميل"), float(lr.slope), digits=4)
    res.table("pairs", L("Data pairs", "أزواج البيانات"), [("x", L("X", "X")), ("y", L("Y", "Y")), ("label", L("Label", "التسمية"))],
              [{"x": r["x"], "y": r["y"], "label": r.get("label") or ""} for r in rows])

    def build(lang):
        gx = np.linspace(x.min(), x.max(), 50)
        return F.figure([F.markers(x, y, F.tr(lang, "Observations", "المشاهدات"), F.ACCENT),
                         F.line(gx, lr.intercept + lr.slope * gx, F.tr(lang, "Trend line", "خط الاتجاه"), F.INK, mode="lines", dash="dash")],
                        F.layout("X", "Y", height=380))

    res.chart("scatter", L("Scatter diagram", "مخطط الانتشار"), build)
    s_en, s_ar = _strength(pr.statistic)
    direction = ("positive", "طردية") if pr.statistic > 0 else ("negative", "عكسية")
    sig = pr.pvalue < 0.05
    res.insight("critical" if sig and abs(pr.statistic) >= 0.6 else "info",
                f"{s_en.capitalize()} {direction[0]} relationship (r = {pr.statistic:.2f}, p {pval(pr.pvalue)}){'' if sig else ' — not statistically significant'}.",
                f"علاقة {direction[1]} {s_ar} (r = {pr.statistic:.2f}، p {pval(pr.pvalue)}){'' if sig else ' — غير دالة إحصائيًا'}.", key="relationship")
    if abs(sr.statistic) - abs(pr.statistic) > 0.15:
        res.insight("warning", "Rank correlation is clearly stronger than linear correlation: the relationship may be curved or affected by outliers.",
                    "ارتباط الرتب أقوى بوضوح من الارتباط الخطي؛ قد تكون العلاقة منحنية أو متأثرة بقيم شاذة.", key="nonlinear")
    res.insight("info", "Correlation does not prove causation — confirm with a designed experiment or process knowledge.",
                "الارتباط لا يثبت السببية؛ أكّد ذلك بتجربة مصممة أو بمعرفة العملية.", key="causation")
    return res


def run_regression(rows, params, ctx) -> Result:
    x, y = _xy(rows)
    n = len(x)
    lr = st.linregress(x, y)
    pred = lr.intercept + lr.slope * x
    resid = y - pred
    dof = n - 2
    s = math.sqrt(float(np.sum(resid ** 2)) / dof) if dof > 0 else float("nan")
    tcrit = float(st.t.ppf(0.975, dof)) if dof > 0 else float("nan")
    res = Result()
    res.metric("n", L("Observations", "المشاهدات"), n)
    res.metric("intercept", L("Intercept (b0)", "الثابت (b0)"), float(lr.intercept), digits=4)
    res.metric("slope", L("Slope (b1)", "الميل (b1)"), float(lr.slope), digits=4)
    res.metric("r_squared", L("R²", "معامل التحديد R²"), float(lr.rvalue ** 2), digits=4)
    res.metric("p_value", L("p-value (slope)", "القيمة الاحتمالية (الميل)"), float(lr.pvalue), digits=4)
    if dof > 0:
        res.metric("std_error", L("Residual standard error", "الخطأ المعياري للبواقي"), s, digits=4)
        res.metric("slope_ci_low", L("Slope 95% CI (low)", "حد الثقة الأدنى 95% للميل"), float(lr.slope - tcrit * lr.stderr), digits=4)
        res.metric("slope_ci_high", L("Slope 95% CI (high)", "حد الثقة الأعلى 95% للميل"), float(lr.slope + tcrit * lr.stderr), digits=4)
    xp = params.get("predict_x")
    if xp is not None and dof > 0:
        yp = lr.intercept + lr.slope * xp
        se_pred = s * math.sqrt(1 + 1 / n + (xp - x.mean()) ** 2 / float(np.sum((x - x.mean()) ** 2)))
        res.metric("prediction", L(f"Predicted Y at X = {fmt(xp)}", f"قيمة Y المتوقعة عند X = {fmt(xp)}"), float(yp), digits=4)
        res.metric("prediction_low", L("95% prediction interval (low)", "فترة التنبؤ 95% (الأدنى)"), float(yp - tcrit * se_pred), digits=4)
        res.metric("prediction_high", L("95% prediction interval (high)", "فترة التنبؤ 95% (الأعلى)"), float(yp + tcrit * se_pred), digits=4)
        if xp < x.min() or xp > x.max():
            res.insight("warning", "The prediction is outside the range of the data (extrapolation) and may be unreliable.",
                        "التنبؤ خارج نطاق البيانات (استقراء) وقد لا يكون موثوقًا.", key="extrapolation")
    res.table("fitted", L("Fitted values and residuals", "القيم المطابقة والبواقي"), [
        ("x", L("X", "X")), ("y", L("Y", "Y")), ("fitted", L("Fitted", "المطابقة")), ("residual", L("Residual", "الباقي")),
    ], [{"x": float(x[i]), "y": float(y[i]), "fitted": r6(float(pred[i])), "residual": r6(float(resid[i]))} for i in range(n)])
    eq = f"Y = {num(lr.intercept)} {'+' if lr.slope >= 0 else '−'} {num(abs(lr.slope))}·X"

    def fit(lang):
        gx = np.linspace(x.min(), x.max(), 60)
        data = [F.markers(x, y, F.tr(lang, "Observations", "المشاهدات"), F.ACCENT), F.line(gx, lr.intercept + lr.slope * gx, eq, F.INK, mode="lines")]
        if dof > 0:
            se_m = s * np.sqrt(1 / n + (gx - x.mean()) ** 2 / float(np.sum((x - x.mean()) ** 2)))
            fit_line = lr.intercept + lr.slope * gx
            data += [F.line(gx, fit_line + tcrit * se_m, F.tr(lang, "95% confidence band", "نطاق الثقة 95%"), F.ACCENT_SOFT, mode="lines", dash="dot"),
                     F.line(gx, fit_line - tcrit * se_m, F.tr(lang, "95% confidence band", "نطاق الثقة 95%"), F.ACCENT_SOFT, mode="lines", dash="dot")]
        return F.figure(data, F.layout("X", "Y", height=380))

    def residuals(lang):
        lay = F.layout(F.tr(lang, "Fitted value", "القيمة المطابقة"), F.tr(lang, "Residual", "الباقي"), height=300, legend=False)
        return F.figure([F.markers(pred, resid, F.tr(lang, "Residual", "الباقي"), F.INFO)], F.with_lines(lay, F.hline(0, F.MUTED)))

    res.chart("fit", L("Fitted line", "خط الانحدار"), fit)
    res.chart("residuals", L("Residuals vs fitted", "البواقي مقابل القيم المطابقة"), residuals)
    r2 = lr.rvalue ** 2
    res.insight("critical" if lr.pvalue < 0.05 else "info",
                f"Model: {eq}. X explains {r2 * 100:.1f}% of the variation in Y (p {pval(lr.pvalue)}).",
                f"النموذج: {eq}. يفسّر X نسبة {r2 * 100:.1f}% من التباين في Y (p {pval(lr.pvalue)}).", key="model")
    res.insight("info", f"Each 1-unit increase in X changes Y by {num(lr.slope)} on average.",
                f"كل زيادة بوحدة واحدة في X تغيّر Y بمقدار {num(lr.slope)} في المتوسط.", key="slope")
    if n >= 8:
        p_res = _normality(resid)
        if p_res is not None and p_res < 0.05:
            res.insight("warning", "Residuals are not normal — check for curvature or outliers before trusting the intervals.",
                        "البواقي غير طبيعية التوزيع؛ تحقّق من الانحناء أو القيم الشاذة قبل الاعتماد على الفترات.", key="residuals")
    if n < 10:
        res.insight("info", "Fewer than 10 observations: the model is fragile.", "أقل من 10 مشاهدات: النموذج هش.", key="few")
    return res


# --------------------------------------------------------------------------- groups: box plot, hypothesis, ANOVA

def _groups(rows) -> OrderedDict[str, np.ndarray]:
    g: OrderedDict[str, list[float]] = OrderedDict()
    for r in rows:
        g.setdefault(str(r.get("group") or "").strip() or "All", []).append(r["value"])
    return OrderedDict((k, np.array(v, dtype=float)) for k, v in g.items())


def run_box(rows, params, ctx) -> Result:
    groups = _groups(rows)
    if sum(len(v) for v in groups.values()) < 5:
        fail("too_few_values", "At least 5 values are needed.", "يلزم 5 قيم على الأقل.")
    res = Result()
    table = []
    outliers_total = 0
    for name, v in groups.items():
        q1, med, q3 = (float(q) for q in np.percentile(v, [25, 50, 75]))
        iqr = q3 - q1
        lo_f, hi_f = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        outs = v[(v < lo_f) | (v > hi_f)]
        outliers_total += len(outs)
        table.append({"group": name, "n": len(v), "min": float(v.min()), "q1": q1, "median": med, "q3": q3, "max": float(v.max()),
                      "iqr": iqr, "outliers": len(outs), "outlier_values": ", ".join(fmt(float(o)) for o in outs[:10])})
    res.metric("groups", L("Groups", "المجموعات"), len(groups))
    res.metric("n", L("Values", "عدد القيم"), sum(len(v) for v in groups.values()))
    res.metric("outliers", L("Outliers (1.5×IQR rule)", "القيم الشاذة (قاعدة 1.5×IQR)"), outliers_total)
    res.table("summary", L("Five-number summary", "الملخص الخماسي"), [
        ("group", L("Group", "المجموعة")), ("n", L("n", "العدد")), ("min", L("Min", "الأدنى")), ("q1", L("Q1", "الربيع الأول")),
        ("median", L("Median", "الوسيط")), ("q3", L("Q3", "الربيع الثالث")), ("max", L("Max", "الأعلى")), ("iqr", L("IQR", "المدى الربيعي")),
        ("outliers", L("Outliers", "الشاذة")), ("outlier_values", L("Outlier values", "قيم الشاذة")),
    ], [{k: (r6(v) if isinstance(v, float) else v) for k, v in r.items()} for r in table])

    def build(lang):
        data = [{"type": "box", "y": v.tolist(), "name": name if name != "All" else F.tr(lang, "All", "الكل"), "marker": {"color": F.SERIES[i % len(F.SERIES)]},
                 "boxpoints": "outliers"} for i, (name, v) in enumerate(groups.items())]
        return F.figure(data, F.layout(None, F.tr(lang, "Value", "القيمة"), height=380, legend=False))

    res.chart("box", L("Box plot", "مخطط الصندوق"), build)
    if len(groups) > 1:
        hi = max(table, key=lambda r: r["median"])
        lo = min(table, key=lambda r: r["median"])
        res.insight("info", f"Highest median: {hi['group']} ({fmt(hi['median'])}); lowest: {lo['group']} ({fmt(lo['median'])}).",
                    f"أعلى وسيط: {hi['group']} ({fmt(hi['median'])})؛ وأدناه: {lo['group']} ({fmt(lo['median'])}).", key="medians")
        wide = max(table, key=lambda r: r["iqr"])
        res.insight("info", f"Most spread: {wide['group']} (IQR {fmt(wide['iqr'])}).", f"أكبر تشتت: {wide['group']} (المدى الربيعي {fmt(wide['iqr'])}).", key="spread")
        res.insight("info", "To test whether the group differences are real, run ANOVA or a hypothesis test.",
                    "لاختبار ما إذا كانت الفروق بين المجموعات حقيقية، استخدم تحليل التباين أو اختبار الفرضيات.", key="next")
    if outliers_total:
        res.insight("warning", f"{outliers_total} outlier(s) found — check whether they are data errors or real special causes.",
                    f"تم العثور على {outliers_total} قيمة شاذة؛ تحقّق مما إذا كانت أخطاء بيانات أم أسبابًا خاصة حقيقية.", key="outliers")
    return res


def run_hypothesis(rows, params, ctx) -> Result:
    alpha = float(params.get("alpha") or 0.05)
    alternative = params.get("alternative") or "two-sided"
    groups = _groups(rows)
    test = params.get("test") or "auto"
    if test == "auto":
        test = "two_sample" if len(groups) == 2 else "one_sample"
    res = Result()
    if test == "one_sample":
        mu = params.get("mu")
        if mu is None:
            fail("mu_required", "Enter the reference value (μ₀) to compare the mean against.", "أدخل القيمة المرجعية (μ₀) لمقارنة المتوسط بها.", column="mu")
        x = _values(rows)
        if len(x) < 3:
            fail("too_few_values", "At least 3 values are needed.", "يلزم 3 قيم على الأقل.")
        _require_variation(x, VALUE.label)
        flag_outliers(res, rows, "value", VALUE.label)
        t = st.ttest_1samp(x, mu, alternative=alternative)
        ci = t.confidence_interval(1 - alpha)
        d = (x.mean() - mu) / x.std(ddof=1)
        res.metric("test", L("Test", "الاختبار"), "one_sample_t", display=L("One-sample t-test", "اختبار t لعينة واحدة"))
        res.metric("n", L("Values", "عدد القيم"), len(x))
        res.metric("mean", L("Sample mean", "متوسط العينة"), float(x.mean()), digits=4)
        res.metric("mu", L("Reference value μ₀", "القيمة المرجعية μ₀"), float(mu), digits=4)
        res.metric("t", L("t statistic", "إحصاءة t"), float(t.statistic), digits=3)
        res.metric("df", L("Degrees of freedom", "درجات الحرية"), int(len(x) - 1))
        res.metric("p_value", L("p-value", "القيمة الاحتمالية"), float(t.pvalue), digits=4)
        res.metric("ci_low", L(f"{(1 - alpha) * 100:g}% CI of mean (low)", f"فترة الثقة {(1 - alpha) * 100:g}% للمتوسط (الأدنى)"), float(ci.low), digits=4)
        res.metric("ci_high", L(f"{(1 - alpha) * 100:g}% CI of mean (high)", f"فترة الثقة {(1 - alpha) * 100:g}% للمتوسط (الأعلى)"), float(ci.high), digits=4)
        res.metric("effect_size", L("Effect size (Cohen's d)", "حجم الأثر (كوهين d)"), float(d), digits=3)
        rej = t.pvalue < alpha
        res.insight("critical" if rej else "positive",
                    f"{'Reject' if rej else 'Do not reject'} H₀ at α = {alpha:g}: the mean ({num(x.mean())}) {'differs' if rej else 'is not shown to differ'} from {mu:g} (p {pval(t.pvalue)}).",
                    f"{'نرفض' if rej else 'لا نرفض'} فرضية العدم عند α = {alpha:g}: المتوسط ({num(x.mean())}) {'يختلف' if rej else 'لم يثبت اختلافه'} عن {mu:g} (p {pval(t.pvalue)}).", key="decision")
        groups_for_plot = OrderedDict([("All", x)])
    else:
        if len(groups) != 2:
            fail("two_groups_required", f"The two-sample test needs exactly 2 groups (found {len(groups)}). Use ANOVA for more.",
                 f"يتطلب اختبار العينتين مجموعتين بالضبط (الموجود {len(groups)}). استخدم تحليل التباين لأكثر من ذلك.", column="group")
        (na, a), (nb, b) = groups.items()
        if len(a) < 2 or len(b) < 2:
            fail("too_few_values", "Each group needs at least 2 values.", "تحتاج كل مجموعة إلى قيمتين على الأقل.")
        if np.ptp(a) == 0 and np.ptp(b) == 0:
            fail("no_variation", "Both groups have no variation.", "لا يوجد تباين في المجموعتين.")
        t = st.ttest_ind(a, b, equal_var=False, alternative=alternative)
        ci = t.confidence_interval(1 - alpha)
        mw = st.mannwhitneyu(a, b, alternative=alternative)
        sp = math.sqrt(((len(a) - 1) * a.var(ddof=1) + (len(b) - 1) * b.var(ddof=1)) / (len(a) + len(b) - 2))
        d = (a.mean() - b.mean()) / sp if sp else 0.0
        res.metric("test", L("Test", "الاختبار"), "welch_t", display=L("Two-sample t-test (Welch)", "اختبار t لعينتين (ويلش)"))
        res.metric("mean_a", L(f"Mean of {na}", f"متوسط {na}"), float(a.mean()), digits=4)
        res.metric("mean_b", L(f"Mean of {nb}", f"متوسط {nb}"), float(b.mean()), digits=4)
        res.metric("difference", L("Difference (A − B)", "الفرق (A − B)"), float(a.mean() - b.mean()), digits=4)
        res.metric("t", L("t statistic", "إحصاءة t"), float(t.statistic), digits=3)
        res.metric("df", L("Degrees of freedom", "درجات الحرية"), float(t.df), digits=1)
        res.metric("p_value", L("p-value", "القيمة الاحتمالية"), float(t.pvalue), digits=4)
        res.metric("ci_low", L(f"{(1 - alpha) * 100:g}% CI of difference (low)", f"فترة الثقة {(1 - alpha) * 100:g}% للفرق (الأدنى)"), float(ci.low), digits=4)
        res.metric("ci_high", L(f"{(1 - alpha) * 100:g}% CI of difference (high)", f"فترة الثقة {(1 - alpha) * 100:g}% للفرق (الأعلى)"), float(ci.high), digits=4)
        res.metric("effect_size", L("Effect size (Cohen's d)", "حجم الأثر (كوهين d)"), float(d), digits=3)
        res.metric("mann_whitney_p", L("Mann-Whitney p-value (non-parametric check)", "القيمة الاحتمالية لمان-ويتني (تحقق لا معلمي)"), float(mw.pvalue), digits=4)
        rej = t.pvalue < alpha
        res.insight("critical" if rej else "positive",
                    f"{'Reject' if rej else 'Do not reject'} H₀ at α = {alpha:g}: {na} and {nb} {'differ' if rej else 'are not shown to differ'} (difference {num(a.mean() - b.mean())}, p {pval(t.pvalue)}).",
                    f"{'نرفض' if rej else 'لا نرفض'} فرضية العدم عند α = {alpha:g}: {na} و{nb} {'مختلفتان' if rej else 'لم يثبت اختلافهما'} (الفرق {num(a.mean() - b.mean())}، p {pval(t.pvalue)}).", key="decision")
        if (mw.pvalue < alpha) != rej:
            res.insight("warning", "The non-parametric test disagrees with the t-test — check normality and outliers.",
                        "الاختبار اللامعلمي لا يتفق مع اختبار t؛ تحقّق من الطبيعية والقيم الشاذة.", key="disagree")
        groups_for_plot = groups
    if abs(d) < 0.2 and rej:
        res.insight("info", "Statistically significant but the effect is small — judge whether it matters in practice.",
                    "الفرق دال إحصائيًا لكن الأثر صغير؛ قيّم أهميته العملية.", key="small_effect")
    res.table("groups", L("Group statistics", "إحصاءات المجموعات"), [
        ("group", L("Group", "المجموعة")), ("n", L("n", "العدد")), ("mean", L("Mean", "المتوسط")), ("std", L("Std. dev.", "الانحراف المعياري")),
    ], [{"group": k, "n": len(v), "mean": r6(float(v.mean())), "std": r6(float(v.std(ddof=1))) if len(v) > 1 else None} for k, v in groups_for_plot.items()])

    def build(lang):
        data = [{"type": "box", "y": v.tolist(), "name": k, "marker": {"color": F.SERIES[i % 8]}, "boxpoints": "all", "jitter": 0.3}
                for i, (k, v) in enumerate(groups_for_plot.items())]
        lay = F.layout(None, F.tr(lang, "Value", "القيمة"), height=360, legend=False)
        if test == "one_sample":
            F.with_lines(lay, F.hline(float(params["mu"]), F.AMBER, "μ₀"))
        return F.figure(data, lay)

    res.chart("groups", L("Data by group", "البيانات حسب المجموعة"), build)
    return res


def run_anova(rows, params, ctx) -> Result:
    alpha = float(params.get("alpha") or 0.05)
    groups = _groups(rows)
    if len(groups) < 2:
        fail("two_groups_required", "ANOVA needs at least 2 groups.", "يحتاج تحليل التباين إلى مجموعتين على الأقل.", column="group")
    for k, v in groups.items():
        if len(v) < 2:
            fail("too_few_values", f"Group \"{k}\" needs at least 2 values.", f"تحتاج المجموعة \"{k}\" إلى قيمتين على الأقل.", column="group")
    allv = np.concatenate(list(groups.values()))
    _require_variation(allv, VALUE.label)
    f = st.f_oneway(*groups.values())
    grand = allv.mean()
    ssb = float(sum(len(v) * (v.mean() - grand) ** 2 for v in groups.values()))
    ssw = float(sum(((v - v.mean()) ** 2).sum() for v in groups.values()))
    k, N = len(groups), len(allv)
    dfb, dfw = k - 1, N - k
    if ssw == 0:
        fail("no_within_variation", "There is no variation inside the groups, so ANOVA cannot be computed.", "لا يوجد تباين داخل المجموعات، فلا يمكن حساب تحليل التباين.")
    lev = st.levene(*groups.values())
    res = Result()
    res.metric("groups", L("Groups", "المجموعات"), k)
    res.metric("n", L("Values", "عدد القيم"), N)
    res.metric("f", L("F statistic", "إحصاءة F"), float(f.statistic), digits=3)
    res.metric("p_value", L("p-value", "القيمة الاحتمالية"), float(f.pvalue), digits=4)
    res.metric("eta_squared", L("Effect size (η²)", "حجم الأثر (η²)"), ssb / (ssb + ssw), digits=3)
    res.metric("levene_p", L("Equal-variance test p (Levene)", "القيمة الاحتمالية لتساوي التباين (ليفين)"), float(lev.pvalue), digits=4)
    res.table("anova", L("ANOVA table", "جدول تحليل التباين"), [
        ("source", L("Source", "المصدر")), ("ss", L("SS", "مجموع المربعات")), ("df", L("df", "درجات الحرية")), ("ms", L("MS", "متوسط المربعات")),
        ("f", L("F", "F")), ("p", L("p", "p")),
    ], [{"source": L("Between groups", "بين المجموعات"), "ss": r6(ssb), "df": dfb, "ms": r6(ssb / dfb), "f": round(float(f.statistic), 4), "p": r6(float(f.pvalue))},
        {"source": L("Within groups", "داخل المجموعات"), "ss": r6(ssw), "df": dfw, "ms": r6(ssw / dfw), "f": None, "p": None},
        {"source": L("Total", "الإجمالي"), "ss": r6(ssb + ssw), "df": N - 1, "ms": None, "f": None, "p": None}])
    res.table("groups", L("Group means", "متوسطات المجموعات"), [
        ("group", L("Group", "المجموعة")), ("n", L("n", "العدد")), ("mean", L("Mean", "المتوسط")), ("std", L("Std. dev.", "الانحراف المعياري")),
    ], [{"group": g, "n": len(v), "mean": r6(float(v.mean())), "std": r6(float(v.std(ddof=1)))} for g, v in groups.items()])
    sig_pairs = []
    if hasattr(st, "tukey_hsd") and f.pvalue < alpha:
        tk = st.tukey_hsd(*groups.values())
        names = list(groups.keys())
        pairs = []
        for i, j in itertools.combinations(range(k), 2):
            p = float(tk.pvalue[i, j])
            pairs.append({"pair": f"{names[i]} − {names[j]}", "diff": r6(float(groups[names[i]].mean() - groups[names[j]].mean())), "p": r6(p),
                          "significant": L("Yes", "نعم") if p < alpha else L("No", "لا")})
            if p < alpha:
                sig_pairs.append(f"{names[i]} / {names[j]}")
        res.table("tukey", L("Pairwise comparisons (Tukey HSD)", "المقارنات الثنائية (توكي HSD)"), [
            ("pair", L("Pair", "الزوج")), ("diff", L("Mean difference", "فرق المتوسطين")), ("p", L("p", "p")), ("significant", L("Significant", "دال")),
        ], pairs)

    def build(lang):
        data = [{"type": "box", "y": v.tolist(), "name": g, "marker": {"color": F.SERIES[i % 8]}, "boxpoints": "all", "jitter": 0.3}
                for i, (g, v) in enumerate(groups.items())]
        data.append(F.line(list(groups.keys()), [float(v.mean()) for v in groups.values()], F.tr(lang, "Mean", "المتوسط"), F.INK, dash="dot"))
        return F.figure(data, F.layout(None, F.tr(lang, "Value", "القيمة"), height=380, legend=False))

    res.chart("groups", L("Values by group", "القيم حسب المجموعة"), build)
    rej = f.pvalue < alpha
    res.insight("critical" if rej else "positive",
                f"{'At least one group mean differs' if rej else 'No significant difference between group means'} (F = {f.statistic:.2f}, p {pval(f.pvalue)}, α = {alpha:g}).",
                f"{'يختلف متوسط مجموعة واحدة على الأقل' if rej else 'لا يوجد فرق دال بين متوسطات المجموعات'} (F = {f.statistic:.2f}، p {pval(f.pvalue)}، α = {alpha:g}).", key="decision")
    if sig_pairs:
        res.insight("info", f"Pairs that differ (Tukey): {', '.join(sig_pairs)}.", f"الأزواج المختلفة (توكي): {'، '.join(sig_pairs)}.", key="pairs")
    if lev.pvalue < 0.05:
        res.insight("warning", "Group variances are unequal (Levene p < 0.05); interpret the F test with care.",
                    "تباينات المجموعات غير متساوية (ليفين p < 0.05)؛ فسّر اختبار F بحذر.", key="variance")
    return res


# --------------------------------------------------------------------------- acceptance sampling

def run_acceptance(rows, params, ctx) -> Result:
    N, n, c = params.get("lot_size"), int(params["sample_size"]), int(params["acceptance_number"])
    aql, ltpd = params.get("aql"), params.get("ltpd")
    if c >= n:
        fail("c_ge_n", "The acceptance number must be smaller than the sample size.", "يجب أن يكون رقم القبول أصغر من حجم العينة.", column="acceptance_number")
    if N is not None and n > N:
        fail("n_gt_N", "The sample cannot be larger than the lot.", "لا يمكن أن تكون العينة أكبر من الدفعة.", column="sample_size")
    if aql is not None and ltpd is not None and aql >= ltpd:
        fail("aql_ltpd", "AQL must be lower than LTPD.", "يجب أن يكون AQL أقل من LTPD.", column="aql")
    use_hyper = N is not None and n / N > 0.1

    def pa(p_pct: float) -> float:
        p = p_pct / 100
        if use_hyper:
            D = round(p * N)
            return float(st.hypergeom.cdf(c, int(N), int(D), n))
        return float(st.binom.cdf(c, n, p))

    top = max(10.0, (ltpd or 0) * 1.6, (aql or 0) * 4)
    grid = np.round(np.linspace(0, top, 81), 4)
    curve = [pa(p) for p in grid]
    factor = (N - n) / N if N else 1
    aoq = [curve[i] * grid[i] * factor for i in range(len(grid))]
    aoql_i = int(np.argmax(aoq))
    # The grid only brackets the maximum; refine it so the AOQL is exact, not the best of 81 grid points.
    lo_p, hi_p = float(grid[max(aoql_i - 1, 0)]), float(grid[min(aoql_i + 1, len(grid) - 1)])
    aoql_value, aoql_at = float(aoq[aoql_i]), float(grid[aoql_i])
    if use_hyper:
        for D in range(int(np.floor(lo_p / 100 * N)), int(np.ceil(hi_p / 100 * N)) + 1):
            p_pct = D / N * 100
            v = pa(p_pct) * p_pct * factor
            if v > aoql_value:
                aoql_value, aoql_at = v, p_pct
    else:
        from scipy.optimize import minimize_scalar
        opt_r = minimize_scalar(lambda p_pct: -pa(p_pct) * p_pct * factor, bounds=(lo_p, hi_p), method="bounded",
                                options={"xatol": 1e-9})
        if opt_r.success and -opt_r.fun > aoql_value:
            aoql_value, aoql_at = float(-opt_r.fun), float(opt_r.x)
    res = Result()
    res.metric("sample_size", L("Sample size (n)", "حجم العينة (n)"), n)
    res.metric("acceptance_number", L("Acceptance number (c)", "رقم القبول (c)"), c)
    if aql is not None:
        res.metric("pa_aql", L(f"Probability of accepting at AQL {fmt(aql)}%", f"احتمال القبول عند AQL {fmt(aql)}%"), pa(aql) * 100, "%", 1, display=pct(pa(aql) * 100))
        res.metric("producer_risk", L("Producer's risk (α)", "مخاطرة المنتج (α)"), (1 - pa(aql)) * 100, "%", 1, display=pct((1 - pa(aql)) * 100))
    if ltpd is not None:
        res.metric("pa_ltpd", L(f"Probability of accepting at LTPD {fmt(ltpd)}%", f"احتمال القبول عند LTPD {fmt(ltpd)}%"), pa(ltpd) * 100, "%", 1, display=pct(pa(ltpd) * 100))
        res.metric("consumer_risk", L("Consumer's risk (β)", "مخاطرة المستهلك (β)"), pa(ltpd) * 100, "%", 1, display=pct(pa(ltpd) * 100))
    res.metric("aoql", L("AOQL (worst average outgoing quality)", "أسوأ متوسط لجودة المخرجات (AOQL)"), aoql_value, "%", 2, display=pct(aoql_value, 2))
    res.metric("aoql_at", L("Incoming % defective at the AOQL", "نسبة المعيب الواردة عند AOQL"), aoql_at, "%", 3, display=pct(aoql_at, 3))
    res.metric("model", L("Probability model", "النموذج الاحتمالي"), "hypergeometric" if use_hyper else "binomial",
               display=L("Hypergeometric (finite lot)", "فوق هندسي (دفعة محدودة)") if use_hyper else L("Binomial", "ثنائي الحدين"))
    res.table("oc", L("Operating characteristic", "منحنى خصائص التشغيل"), [
        ("p", L("Lot % defective", "نسبة المعيب في الدفعة %")), ("pa", L("Probability of acceptance %", "احتمال القبول %")), ("aoq", L("AOQ %", "متوسط جودة المخرجات %")),
    ], [{"p": float(grid[i]), "pa": round(curve[i] * 100, 3), "aoq": round(aoq[i], 4)} for i in range(0, len(grid), 4)])

    def build(lang):
        lay = F.layout(F.tr(lang, "Lot % defective", "نسبة المعيب في الدفعة %"), F.tr(lang, "Probability of acceptance %", "احتمال القبول %"), height=360, y_range=[0, 102], legend=False)
        lines = []
        if aql is not None:
            lines.append(F.vline(aql, F.ACCENT, "AQL"))
        if ltpd is not None:
            lines.append(F.vline(ltpd, F.DANGER, "LTPD"))
        return F.figure([F.line(grid, [v * 100 for v in curve], F.tr(lang, "OC curve", "منحنى OC"), F.ACCENT, mode="lines", width=2.5)], F.with_lines(lay, *lines))

    res.chart("oc", L("OC curve", "منحنى خصائص التشغيل"), build)
    res.insight("info", f"Plan: inspect {n} units, accept the lot if {c} or fewer are defective.", f"الخطة: افحص {n} وحدة، واقبل الدفعة إذا كان عدد المعيب {c} أو أقل.", key="plan")
    if aql is not None:
        a = (1 - pa(aql)) * 100
        res.insight("warning" if a > 10 else "positive", f"Good lots at AQL are rejected {pct(a)} of the time (target ≤ 5%).",
                    f"تُرفض الدفعات الجيدة عند AQL بنسبة {pct(a)} (المستهدف ≤ 5%).", key="alpha")
    if ltpd is not None:
        b = pa(ltpd) * 100
        res.insight("critical" if b > 10 else "positive", f"Bad lots at LTPD are still accepted {pct(b)} of the time (target ≤ 10%).",
                    f"تُقبل الدفعات السيئة عند LTPD بنسبة {pct(b)} (المستهدف ≤ 10%).", key="beta")
    return res


# --------------------------------------------------------------------------- DOE (2-level full factorial)

LEVELS = [{"value": "low", "label": L("Low (−1)", "منخفض (−1)"), "aliases": ["-1", "−1", "-", "lo", "l", "منخفض"]},
          {"value": "high", "label": L("High (+1)", "مرتفع (+1)"), "aliases": ["1", "+1", "+", "hi", "h", "مرتفع"]}]


def run_doe(rows, params, ctx) -> Result:
    factors = ["a", "b"] + (["c"] if any(r.get("c") for r in rows) else [])
    if any(r.get("c") for r in rows) and not all(r.get("c") for r in rows):
        fail("factor_c_partial", "Factor C is filled in some rows only. Fill it everywhere or leave it empty.", "العامل C معبأ في بعض الصفوف فقط. املأه في جميع الصفوف أو اتركه فارغًا.", column="c")
    names = {f: (params.get(f"name_{f}") or f.upper()) for f in factors}
    X = np.array([[-1.0 if r[f] == "low" else 1.0 for f in factors] for r in rows])
    y = _values(rows, "response")
    combos = {tuple(row) for row in X}
    needed = set(itertools.product([-1.0, 1.0], repeat=len(factors)))
    missing = needed - combos
    if missing:
        fail("incomplete_design", f"The design is incomplete: {len(missing)} of {len(needed)} factor-level combinations have no run.",
             f"التصميم غير مكتمل: {len(missing)} من أصل {len(needed)} توليفات مستويات بلا تجربة.")
    counts = [sum(1 for row in X if tuple(row) == cmb) for cmb in sorted(needed)]
    balanced = len(set(counts)) == 1
    terms = []
    for k in range(1, len(factors) + 1):
        for combo in itertools.combinations(range(len(factors)), k):
            col = np.prod(X[:, combo], axis=1)
            effect = float(y[col > 0].mean() - y[col < 0].mean())
            terms.append({"term": "×".join(names[factors[i]] for i in combo), "effect": effect, "coef": effect / 2, "order": k})
    _require_variation(y, L("Response", "الاستجابة"))
    reps = min(counts)
    p_available = balanced and reps >= 2
    if p_available:
        groups = {}
        for row, v in zip(X, y):
            groups.setdefault(tuple(row), []).append(v)
        pure = sum(float(np.sum((np.array(v) - np.mean(v)) ** 2)) for v in groups.values())
        df_e = len(y) - len(groups)
        s2 = pure / df_e if df_e else 0
        se = math.sqrt(4 * s2 / len(y)) if s2 > 0 else 0
        for t in terms:
            if se > 0:
                tval = t["effect"] / se
                t["p"] = float(2 * st.t.sf(abs(tval), df_e))
    terms.sort(key=lambda t: -abs(t["effect"]))
    res = Result()
    res.metric("runs", L("Runs", "عدد التجارب"), len(y))
    res.metric("factors", L("Factors", "العوامل"), len(factors))
    res.metric("replicates", L("Replicates per combination", "التكرارات لكل توليفة"), reps)
    res.metric("mean_response", L("Mean response", "متوسط الاستجابة"), float(y.mean()), digits=4)
    res.metric("largest_effect", L("Largest effect", "أكبر أثر"), terms[0]["term"], display=terms[0]["term"])
    res.table("effects", L("Effects", "الآثار"), [
        ("term", L("Term", "الحد")), ("effect", L("Effect", "الأثر")), ("coef", L("Coefficient", "المعامل")), ("p", L("p-value", "القيمة الاحتمالية")),
    ], [{"term": t["term"], "effect": r6(t["effect"]), "coef": r6(t["coef"]), "p": r6(t["p"]) if "p" in t else None} for t in terms])
    means = []
    for i, f in enumerate(factors):
        means.append({"factor": names[f], "low": r6(float(y[X[:, i] < 0].mean())), "high": r6(float(y[X[:, i] > 0].mean()))})
    res.table("main_effects", L("Main-effect means", "متوسطات الآثار الرئيسية"), [
        ("factor", L("Factor", "العامل")), ("low", L("Mean at low", "المتوسط عند المنخفض")), ("high", L("Mean at high", "المتوسط عند المرتفع")),
    ], means)

    def pareto_fx(lang):
        ts = list(reversed(terms))
        colors = [F.DANGER if t.get("p", 1) < 0.05 else F.ACCENT for t in ts]
        return F.figure([F.bar([abs(t["effect"]) for t in ts], [t["term"] for t in ts], F.tr(lang, "|Effect|", "|الأثر|"), colors, orientation="h")],
                        F.layout(F.tr(lang, "Absolute effect", "القيمة المطلقة للأثر"), None, height=300, legend=False))

    def main_fx(lang):
        data = [F.line([F.tr(lang, "Low", "منخفض"), F.tr(lang, "High", "مرتفع")], [m["low"], m["high"]], m["factor"], F.SERIES[i]) for i, m in enumerate(means)]
        return F.figure(data, F.layout(F.tr(lang, "Level", "المستوى"), F.tr(lang, "Mean response", "متوسط الاستجابة"), height=320, x_type="category"))

    res.chart("pareto_effects", L("Pareto of effects", "مخطط باريتو للآثار"), pareto_fx)
    res.chart("main_effects", L("Main-effects plot", "مخطط الآثار الرئيسية"), main_fx)
    top = terms[0]
    res.insight("critical", f"\"{top['term']}\" has the largest effect: moving it from low to high changes the response by {num(top['effect'])}.",
                f"للحد \"{top['term']}\" أكبر أثر: نقله من المستوى المنخفض إلى المرتفع يغيّر الاستجابة بمقدار {num(top['effect'])}.", key="top")
    inter = [t for t in terms if t["order"] > 1 and abs(t["effect"]) >= 0.5 * abs(top["effect"])]
    if inter:
        res.insight("warning", f"Strong interaction: {inter[0]['term']} — set these factors together, not one at a time.",
                    f"تفاعل قوي: {inter[0]['term']} — اضبط هذه العوامل معًا وليس كلًّا على حدة.", key="interaction")
    if p_available:
        sig = [t["term"] for t in terms if t.get("p", 1) < 0.05]
        res.insight("info", f"Significant at 5%: {', '.join(sig) if sig else 'none'}.", f"الدالة عند 5%: {'، '.join(sig) if sig else 'لا يوجد'}.", key="significant")
    else:
        res.insight("info", "No replicates: significance cannot be tested. Judge effects by size, or add replicated runs.",
                    "لا توجد تكرارات: لا يمكن اختبار الدلالة. قيّم الآثار حسب حجمها أو أضف تجارب مكررة.", key="no_reps")
    return res


# --------------------------------------------------------------------------- specs

HIST_SPEC = ToolSpec("histogram", [VALUE], run_histogram, params=[
    Field("bins", L("Number of bars (optional)", "عدد الأعمدة (اختياري)"), "integer", required=False, min=3, max=60),
    Field("lsl", L("Lower spec limit (optional)", "حد المواصفة الأدنى (اختياري)"), "number", required=False),
    Field("usl", L("Upper spec limit (optional)", "حد المواصفة الأعلى (اختياري)"), "number", required=False),
], min_rows=5, example_params={"lsl": 9.90, "usl": 10.10},
    example_rows=[{"value": v} for v in [10.02, 9.98, 10.01, 10.00, 9.97, 10.03, 10.01, 9.99, 10.02, 10.00, 9.98, 10.00, 10.02, 10.01, 9.99, 10.01, 10.04,
                                         10.00, 9.98, 10.02, 10.00, 9.99, 10.01, 10.03, 9.98, 10.02, 10.01, 9.99, 10.00, 10.01, 9.97, 10.00, 10.02, 10.01,
                                         9.99, 10.05, 10.00, 9.96, 10.02, 10.01]])

CAPABILITY_SPEC = ToolSpec("process-capability", [VALUE, Field("subgroup", L("Subgroup (optional)", "المجموعة (اختياري)"), "string", required=False,
                                                               aliases=["sample", "batch", "العينة", "الدفعة"])], run_capability, params=[
    Field("lsl", L("Lower spec limit (LSL)", "حد المواصفة الأدنى (LSL)"), "number", required=False),
    Field("usl", L("Upper spec limit (USL)", "حد المواصفة الأعلى (USL)"), "number", required=False),
    Field("target", L("Target (optional)", "القيمة المستهدفة (اختياري)"), "number", required=False),
], min_rows=10, example_params={"lsl": 9.90, "usl": 10.10, "target": 10.0}, example_rows=HIST_SPEC.example_rows)

SCATTER_SPEC = ToolSpec("scatter", XY + [Field("label", L("Label (optional)", "التسمية (اختياري)"), "string", required=False)], run_scatter, min_rows=3,
                        example_rows=[{"x": x, "y": y} for x, y in [(180, 2.1), (185, 2.4), (190, 2.2), (195, 2.9), (200, 3.1), (205, 3.0), (210, 3.6), (215, 3.8),
                                                                     (220, 3.7), (225, 4.3), (230, 4.4), (235, 4.9)]])

REGRESSION_SPEC = ToolSpec("regression", XY, run_regression, params=[
    Field("predict_x", L("Predict Y at X = (optional)", "تنبؤ Y عند X = (اختياري)"), "number", required=False)], min_rows=3,
    example_params={"predict_x": 212}, example_rows=SCATTER_SPEC.example_rows)

BOX_SPEC = ToolSpec("box-plot", [VALUE, GROUP], run_box, min_rows=5,
                    example_rows=[{"group": g, "value": v} for g, vals in [("Line 1", [5.1, 5.3, 5.0, 5.2, 5.4, 5.1, 5.2, 6.4]), ("Line 2", [5.6, 5.8, 5.7, 5.9, 5.5, 5.8, 5.7, 5.6]),
                                                                           ("Line 3", [5.2, 5.0, 5.4, 4.9, 5.6, 5.1, 5.3, 4.8])] for v in vals])

ALPHA = Field("alpha", L("Significance level (α)", "مستوى الدلالة (α)"), "number", required=False, min=0.001, max=0.2, default=0.05)

HYPOTHESIS_SPEC = ToolSpec("hypothesis-testing", [VALUE, GROUP], run_hypothesis, params=[
    Field("test", L("Test", "الاختبار"), "select", required=False, default="auto", options=[
        opt("auto", "Choose from the data", "اختيار حسب البيانات"), opt("one_sample", "One-sample t-test (mean vs. reference)", "اختبار t لعينة واحدة (المتوسط مقابل مرجع)"),
        opt("two_sample", "Two-sample t-test (group A vs. B)", "اختبار t لعينتين (المجموعة A مقابل B)")]),
    Field("mu", L("Reference value μ₀ (one-sample)", "القيمة المرجعية μ₀ (عينة واحدة)"), "number", required=False),
    ALPHA,
    Field("alternative", L("Alternative hypothesis", "الفرضية البديلة"), "select", required=False, default="two-sided", options=[
        opt("two-sided", "Different (≠)", "مختلف (≠)"), opt("less", "Less than (<)", "أقل من (<)"), opt("greater", "Greater than (>)", "أكبر من (>)")]),
], min_rows=3, example_params={"test": "two_sample", "alpha": 0.05, "alternative": "two-sided"},
    example_rows=[{"group": g, "value": v} for g, vals in [("Supplier A", [12.1, 11.8, 12.4, 12.0, 11.9, 12.3, 12.2, 11.7, 12.0, 12.1]),
                                                           ("Supplier B", [12.6, 12.9, 12.4, 12.8, 12.5, 13.0, 12.7, 12.6, 12.9, 12.5])] for v in vals])

ANOVA_SPEC = ToolSpec("anova", [VALUE, Field("group", L("Group", "المجموعة"), "string", aliases=GROUP.aliases)], run_anova, params=[ALPHA], min_rows=4,
                      example_params={"alpha": 0.05}, example_rows=BOX_SPEC.example_rows)

ACCEPTANCE_SPEC = ToolSpec("acceptance-sampling", [], run_acceptance, params=[
    Field("lot_size", L("Lot size (N, optional)", "حجم الدفعة (N، اختياري)"), "integer", required=False, min=1),
    Field("sample_size", L("Sample size (n)", "حجم العينة (n)"), "integer", min=1),
    Field("acceptance_number", L("Acceptance number (c)", "رقم القبول (c)"), "integer", min=0),
    Field("aql", L("AQL % (optional)", "AQL % (اختياري)"), "number", required=False, min=0.01, max=50),
    Field("ltpd", L("LTPD % (optional)", "LTPD % (اختياري)"), "number", required=False, min=0.01, max=80),
], min_rows=0, example_params={"lot_size": 2000, "sample_size": 125, "acceptance_number": 3, "aql": 1.0, "ltpd": 5.0})

DOE_SPEC = ToolSpec("doe", [
    Field("a", L("Factor A level", "مستوى العامل A"), "select", options=LEVELS, aliases=["factor a", "a level", "العامل a"]),
    Field("b", L("Factor B level", "مستوى العامل B"), "select", options=LEVELS, aliases=["factor b", "b level", "العامل b"]),
    Field("c", L("Factor C level (optional)", "مستوى العامل C (اختياري)"), "select", required=False, options=LEVELS, aliases=["factor c", "c level", "العامل c"]),
    Field("response", L("Response", "الاستجابة"), "number", aliases=["y", "result", "output", "yield", "النتيجة", "المردود"]),
], run_doe, params=[
    Field("name_a", L("Name of factor A", "اسم العامل A"), "string", required=False, default="A"),
    Field("name_b", L("Name of factor B", "اسم العامل B"), "string", required=False, default="B"),
    Field("name_c", L("Name of factor C", "اسم العامل C"), "string", required=False, default="C"),
], min_rows=4, example_params={"name_a": "Temperature", "name_b": "Pressure", "name_c": "Time"},
    example_rows=[{"a": a, "b": b, "c": c, "response": y} for (a, b, c), y in zip(
        [(a, b, c) for c in ("-1", "1") for b in ("-1", "1") for a in ("-1", "1")] * 2,
        [60, 72, 54, 68, 52, 83, 45, 80, 62, 74, 52, 66, 50, 85, 47, 78])])
