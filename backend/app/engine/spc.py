"""Statistical process control: variables charts (5), attributes charts (6), run chart (15)."""
from __future__ import annotations

import math
from collections import OrderedDict

import numpy as np

from . import figures as F
from .base import Field, L, Result, ToolSpec, ValidationFailed, err, fail, fmt, opt

# d2 and d3 for subgroup sizes 2..25 (ASTM / AIAG SPC manual tables)
D2 = {2: 1.128, 3: 1.693, 4: 2.059, 5: 2.326, 6: 2.534, 7: 2.704, 8: 2.847, 9: 2.970, 10: 3.078, 11: 3.173, 12: 3.258,
      13: 3.336, 14: 3.407, 15: 3.472, 16: 3.532, 17: 3.588, 18: 3.640, 19: 3.689, 20: 3.735, 21: 3.778, 22: 3.819,
      23: 3.858, 24: 3.895, 25: 3.931}
D3_ = {2: 0.853, 3: 0.888, 4: 0.880, 5: 0.864, 6: 0.848, 7: 0.833, 8: 0.820, 9: 0.808, 10: 0.797, 11: 0.787, 12: 0.778,
       13: 0.770, 14: 0.763, 15: 0.756, 16: 0.750, 17: 0.744, 18: 0.739, 19: 0.734, 20: 0.729, 21: 0.724, 22: 0.720,
       23: 0.716, 24: 0.712, 25: 0.708}


def c4(n: int) -> float:
    return math.sqrt(2 / (n - 1)) * math.exp(math.lgamma(n / 2) - math.lgamma((n - 1) / 2))


def constants(n: int) -> dict[str, float]:
    d2, d3 = D2[n], D3_[n]
    c = c4(n)
    b = 3 * math.sqrt(1 - c * c) / c
    return {"d2": d2, "d3": d3, "A2": 3 / (d2 * math.sqrt(n)), "D3": max(0.0, 1 - 3 * d3 / d2), "D4": 1 + 3 * d3 / d2,
            "c4": c, "A3": 3 / (c * math.sqrt(n)), "B3": max(0.0, 1 - b), "B4": 1 + b}


RULES = {
    1: L("Point beyond a control limit", "نقطة خارج حدود التحكم"),
    2: L("9 points in a row on one side of the centre line", "9 نقاط متتالية في جهة واحدة من الخط المركزي"),
    3: L("6 points in a row steadily rising or falling", "6 نقاط متتالية في ارتفاع أو انخفاض مستمر"),
    5: L("2 of 3 points beyond 2 sigma on the same side", "نقطتان من 3 خارج حد 2 سيجما في الجهة نفسها"),
}


def detect_rules(values: list[float], cl: float, ucl: list[float], lcl: list[float]) -> dict[int, set[int]]:
    """Returns rule number -> indices flagged (0-based)."""
    hits: dict[int, set[int]] = {1: set(), 2: set(), 3: set(), 5: set()}
    n = len(values)
    for i, v in enumerate(values):
        if v > ucl[i] + 1e-12 or v < lcl[i] - 1e-12:
            hits[1].add(i)
    side = [1 if v > cl else -1 if v < cl else 0 for v in values]
    run_len, run_side = 0, 0
    for i, s in enumerate(side):
        if s != 0 and s == run_side:
            run_len += 1
        else:
            run_len, run_side = (1, s) if s != 0 else (0, 0)
        if run_len >= 9:
            hits[2].update(range(i - run_len + 1, i + 1))
    trend = 1
    for i in range(1, n):
        if values[i] > values[i - 1]:
            trend = trend + 1 if i >= 2 and values[i - 1] > values[i - 2] else 2
        elif values[i] < values[i - 1]:
            trend = trend + 1 if i >= 2 and values[i - 1] < values[i - 2] else 2
        else:
            trend = 1
        if trend >= 6:
            hits[3].update(range(i - trend + 1, i + 1))
    for i in range(2, n):
        window = range(i - 2, i + 1)
        for sgn in (1, -1):
            beyond = [j for j in window if (values[j] - cl) * sgn > (2 / 3) * abs((ucl[j] if sgn > 0 else lcl[j]) - cl)]
            if len(beyond) >= 2:
                hits[5].update(beyond)
    return hits


def _control_figure(lang: str, labels, values, cl, ucl, lcl, flagged: set[int], y_title: str) -> dict:
    colors = [F.DANGER if i in flagged else F.ACCENT for i in range(len(values))]
    data = [
        F.line(labels, values, y_title, F.ACCENT, marker_color=colors, marker_size=8),
        F.line(labels, ucl, "UCL", F.DANGER, mode="lines", dash="dash", width=1.5),
        F.line(labels, [cl] * len(labels), "CL", F.INK, mode="lines", width=1.5),
        F.line(labels, lcl, "LCL", F.DANGER, mode="lines", dash="dash", width=1.5),
    ]
    lay = F.layout(F.tr(lang, "Subgroup", "المجموعة الجزئية"), y_title, height=340, x_type="category")
    return F.figure(data, lay)


def _signals_insights(res: Result, hits: dict[int, set[int]], labels: list[str], chart_name: L) -> int:
    flagged = set().union(*hits.values())
    for rule, idx in hits.items():
        if idx:
            pts = ", ".join(str(labels[i]) for i in sorted(idx)[:8]) + ("…" if len(idx) > 8 else "")
            res.insight("critical" if rule == 1 else "warning",
                        f"{chart_name['en']}: {RULES[rule]['en']} — at {pts}.",
                        f"{chart_name['ar']}: {RULES[rule]['ar']} — عند {pts}.", key=f"rule{rule}_{chart_name['en'][:4]}")
    return len(flagged)


def _group(rows: list[dict], size: int | None) -> tuple[list[str], list[list[float]]]:
    if any(r.get("subgroup") for r in rows):
        groups: OrderedDict[str, list[float]] = OrderedDict()
        for r in rows:
            key = str(r.get("subgroup") or "").strip()
            if not key:
                raise ValidationFailed([err("missing_subgroup", "Some rows have a subgroup and others do not.",
                                            "بعض الصفوف لها مجموعة جزئية وبعضها لا.", row=r["_row"], column="subgroup")])
            groups.setdefault(key, []).append(r["value"])
        return list(groups.keys()), list(groups.values())
    vals = [r["value"] for r in rows]
    if size and size > 1:
        k = len(vals) // size
        return [str(i + 1) for i in range(k)], [vals[i * size:(i + 1) * size] for i in range(k)]
    return [str(i + 1) for i in range(len(vals))], [[v] for v in vals]


def run_variables(rows: list[dict], params: dict, ctx: dict) -> Result:
    size = int(params.get("subgroup_size") or 1)
    labels, groups = _group(rows, size)
    res = Result()
    if size > 1 and not any(r.get("subgroup") for r in rows) and len(rows) % size:
        res.insight("warning", f"The last {len(rows) % size} value(s) did not fill a subgroup and were left out.",
                    f"لم تكتمل مجموعة جزئية بآخر {len(rows) % size} قيمة، فتم استبعادها.", key="partial")
    sizes = {len(g) for g in groups}
    if len(sizes) != 1:
        fail("unequal_subgroups", f"All subgroups must have the same size (found sizes {sorted(sizes)}).",
             f"يجب أن تتساوى أحجام المجموعات الجزئية (الأحجام الموجودة {sorted(sizes)}).", column="subgroup")
    n = sizes.pop()
    if n > 25:
        fail("subgroup_too_large", "Subgroups larger than 25 are not supported.", "لا تُدعم المجموعات الجزئية الأكبر من 25.")
    chart = params.get("chart_type") or "auto"
    if chart == "auto":
        chart = "imr" if n == 1 else "xbar_r" if n <= 10 else "xbar_s"
    if chart == "imr" and n != 1:
        fail("chart_mismatch", "The I-MR chart needs individual values (subgroup size 1).", "مخطط I-MR يتطلب قيمًا فردية (حجم مجموعة 1).")
    if chart in ("xbar_r", "xbar_s") and n == 1:
        fail("chart_mismatch", "X̄ charts need subgroups of 2 or more. Add a subgroup column or a subgroup size.",
             "مخططات X̄ تتطلب مجموعات جزئية من 2 فأكثر. أضف عمود المجموعة أو حجمها.")
    k = len(groups)
    if k < 2 or (chart == "imr" and k < 3):
        fail("too_few_points", "At least 3 individual values (or 2 subgroups) are needed.", "يلزم 3 قيم فردية على الأقل (أو مجموعتان جزئيتان).")

    if chart == "imr":
        x = [g[0] for g in groups]
        mr = [abs(x[i] - x[i - 1]) for i in range(1, k)]
        mrbar = float(np.mean(mr))
        if mrbar == 0:
            fail("no_variation", "All values are identical — there is no variation to chart.", "جميع القيم متطابقة، فلا يوجد تباين يمكن رسمه.")
        cl = float(np.mean(x))
        sigma = mrbar / D2[2]
        ucl, lcl = [cl + 3 * sigma] * k, [cl - 3 * sigma] * k
        sec_vals, sec_cl, sec_ucl, sec_lcl = mr, mrbar, [3.267 * mrbar] * (k - 1), [0.0] * (k - 1)
        sec_labels = labels[1:]
        main_name, sec_name = L("Individuals", "القيم الفردية"), L("Moving range", "المدى المتحرك")
    else:
        cst = constants(n)
        x = [float(np.mean(g)) for g in groups]
        cl = float(np.mean(x))
        if chart == "xbar_r":
            sec = [max(g) - min(g) for g in groups]
            rbar = float(np.mean(sec))
            if rbar == 0:
                fail("no_variation", "All subgroup ranges are zero — there is no variation to chart.", "جميع مديات المجموعات صفر، فلا يوجد تباين يمكن رسمه.")
            sigma = rbar / cst["d2"]
            ucl, lcl = [cl + cst["A2"] * rbar] * k, [cl - cst["A2"] * rbar] * k
            sec_vals, sec_cl, sec_ucl, sec_lcl = sec, rbar, [cst["D4"] * rbar] * k, [cst["D3"] * rbar] * k
            sec_name = L("Range", "المدى")
        else:
            sec = [float(np.std(g, ddof=1)) for g in groups]
            sbar = float(np.mean(sec))
            if sbar == 0:
                fail("no_variation", "All subgroup standard deviations are zero.", "جميع الانحرافات المعيارية للمجموعات صفر.")
            sigma = sbar / cst["c4"]
            ucl, lcl = [cl + cst["A3"] * sbar] * k, [cl - cst["A3"] * sbar] * k
            sec_vals, sec_cl, sec_ucl, sec_lcl = sec, sbar, [cst["B4"] * sbar] * k, [cst["B3"] * sbar] * k
            sec_name = L("Standard deviation", "الانحراف المعياري")
        sec_labels = labels
        main_name = L("Subgroup mean (X̄)", "متوسط المجموعة (X̄)")

    hits = detect_rules(x, cl, ucl, lcl)
    sec_hits = {1: {i for i, v in enumerate(sec_vals) if v > sec_ucl[i] + 1e-12 or v < sec_lcl[i] - 1e-12}}
    names = {"imr": L("I-MR", "I-MR"), "xbar_r": L("X̄-R", "X̄-R"), "xbar_s": L("X̄-S", "X̄-S")}
    res.metric("chart_type", L("Chart", "نوع المخطط"), chart, display=names[chart])
    res.metric("subgroups", L("Points plotted", "عدد النقاط"), k)
    res.metric("subgroup_size", L("Subgroup size", "حجم المجموعة"), n)
    res.metric("center_line", L("Centre line", "الخط المركزي"), cl, digits=4)
    res.metric("ucl", L("Upper control limit", "حد التحكم الأعلى"), ucl[0], digits=4)
    res.metric("lcl", L("Lower control limit", "حد التحكم الأدنى"), lcl[0], digits=4)
    res.metric("sigma_within", L("Estimated sigma (within)", "سيجما المقدّرة (داخلية)"), sigma, digits=4)
    flagged = set().union(*hits.values())
    sec_flagged = sec_hits[1]
    res.metric("signals", L("Out-of-control signals", "إشارات خروج عن التحكم"), len(flagged) + len(sec_flagged))

    rows_out = []
    sec_by_label = dict(zip(sec_labels, sec_vals))
    for i, lab in enumerate(labels):
        rules = [str(rn) for rn, idx in hits.items() if i in idx]
        if lab in sec_by_label and sec_labels.index(lab) in sec_flagged:
            rules.append("R1*")
        rows_out.append({"subgroup": lab, "value": round(x[i], 6), "secondary": round(sec_by_label[lab], 6) if lab in sec_by_label else None,
                         "signal": ", ".join(rules) if rules else ""})
    res.table("points", L("Plotted points", "النقاط المرسومة"), [
        ("subgroup", L("Subgroup", "المجموعة")), ("value", main_name), ("secondary", sec_name), ("signal", L("Rules triggered", "القواعد المنطبقة")),
    ], rows_out)
    res.table("limits", L("Control limits", "حدود التحكم"), [
        ("chart", L("Chart", "المخطط")), ("lcl", L("LCL", "الحد الأدنى")), ("cl", L("CL", "الخط المركزي")), ("ucl", L("UCL", "الحد الأعلى")),
    ], [{"chart": main_name, "lcl": round(lcl[0], 6), "cl": round(cl, 6), "ucl": round(ucl[0], 6)},
        {"chart": sec_name, "lcl": round(sec_lcl[0], 6), "cl": round(sec_cl, 6), "ucl": round(sec_ucl[0], 6)}])

    res.chart("main", main_name, lambda lang: _control_figure(lang, labels, x, cl, ucl, lcl, flagged, main_name[lang]))
    res.chart("secondary", sec_name, lambda lang: _control_figure(lang, sec_labels, sec_vals, sec_cl, sec_ucl, sec_lcl, sec_flagged, sec_name[lang]))

    _signals_insights(res, hits, labels, main_name)
    _signals_insights(res, sec_hits, sec_labels, sec_name)
    if not flagged and not sec_flagged:
        res.insight("positive", "No special-cause signals: the process looks stable (in statistical control) over this period.",
                    "لا توجد إشارات لأسباب خاصة؛ تبدو العملية مستقرة (تحت التحكم الإحصائي) خلال هذه الفترة.", key="stable")
    else:
        res.insight("critical", "Investigate the flagged points for special causes before using these limits for capability.",
                    "تحقّق من النقاط المميزة بحثًا عن أسباب خاصة قبل استخدام هذه الحدود في دراسة القدرة.", key="investigate")
    if k < 20:
        res.insight("warning", f"Only {k} points: treat these limits as preliminary (20–25 subgroups are recommended).",
                    f"عدد النقاط {k} فقط؛ اعتبر هذه الحدود مبدئية (يوصى بـ 20 إلى 25 مجموعة).", key="few_points")
    return res


def run_attributes(rows: list[dict], params: dict, ctx: dict) -> Result:
    chart = params.get("chart_type") or "auto"
    has_n = all(r.get("sample_size") for r in rows)
    if chart == "auto":
        chart = "p" if has_n and all(r["defects"] <= r["sample_size"] for r in rows) else "u" if has_n else "c"
    if chart in ("p", "np", "u") and not has_n:
        fail("sample_size_required", "This chart needs a sample size on every row.", "يتطلب هذا المخطط حجم العينة في كل صف.", column="sample_size")
    d = [float(r["defects"]) for r in rows]
    ns = [float(r.get("sample_size") or 0) for r in rows]
    labels = [str(r.get("label") or i + 1) for i, r in enumerate(rows)]
    k = len(d)
    if k < 3:
        fail("too_few_points", "At least 3 samples are needed.", "يلزم 3 عينات على الأقل.")
    if chart in ("p", "np"):
        for r in rows:
            if r["defects"] > r["sample_size"]:
                raise ValidationFailed([err("defectives_gt_n", "Defectives cannot exceed the sample size.", "لا يمكن أن يتجاوز عدد المعيبات حجم العينة.",
                                            row=r["_row"], column="defects")])
    if sum(d) == 0:
        fail("all_zero", "No defects were recorded, so the chart limits cannot be estimated.", "لم تُسجّل أي عيوب، فلا يمكن تقدير حدود المخطط.", column="defects")
    if chart == "p":
        pbar = sum(d) / sum(ns)
        y = [d[i] / ns[i] for i in range(k)]
        cl = pbar
        ucl = [min(1.0, pbar + 3 * math.sqrt(pbar * (1 - pbar) / n)) for n in ns]
        lcl = [max(0.0, pbar - 3 * math.sqrt(pbar * (1 - pbar) / n)) for n in ns]
        yname = L("Proportion defective (p)", "نسبة المعيب (p)")
    elif chart == "np":
        if len(set(ns)) != 1:
            fail("np_constant_n", "The np chart needs the same sample size for every sample; use the p chart instead.",
                 "مخطط np يتطلب حجم عينة ثابتًا؛ استخدم مخطط p بدلًا منه.", column="sample_size")
        n = ns[0]
        pbar = sum(d) / sum(ns)
        y, cl = d, n * pbar
        s = math.sqrt(n * pbar * (1 - pbar))
        ucl, lcl = [cl + 3 * s] * k, [max(0.0, cl - 3 * s)] * k
        yname = L("Number defective (np)", "عدد المعيبات (np)")
    elif chart == "c":
        cbar = sum(d) / k
        y, cl = d, cbar
        ucl, lcl = [cbar + 3 * math.sqrt(cbar)] * k, [max(0.0, cbar - 3 * math.sqrt(cbar))] * k
        yname = L("Defects per sample (c)", "العيوب لكل عينة (c)")
    else:
        ubar = sum(d) / sum(ns)
        y, cl = [d[i] / ns[i] for i in range(k)], ubar
        ucl = [ubar + 3 * math.sqrt(ubar / n) for n in ns]
        lcl = [max(0.0, ubar - 3 * math.sqrt(ubar / n)) for n in ns]
        yname = L("Defects per unit (u)", "العيوب لكل وحدة (u)")

    hits = detect_rules(y, cl, ucl, lcl)
    hits = {1: hits[1], 2: hits[2]}
    flagged = set().union(*hits.values())
    res = Result()
    res.metric("chart_type", L("Chart", "نوع المخطط"), chart, display=L(f"{chart} chart", f"مخطط {chart}"))
    res.metric("samples", L("Samples", "العينات"), k)
    res.metric("center_line", L("Centre line", "الخط المركزي"), cl, digits=4)
    res.metric("ucl", L("Upper control limit", "حد التحكم الأعلى"), ucl[0], digits=4,
               display=fmt(ucl[0], 4) if len(set(round(u, 9) for u in ucl)) == 1 else L("Varies by sample", "يتغير حسب العينة"))
    res.metric("signals", L("Out-of-control signals", "إشارات خروج عن التحكم"), len(flagged))
    res.table("points", L("Plotted points", "النقاط المرسومة"), [
        ("label", L("Sample", "العينة")), ("defects", L("Count", "العدد")), ("n", L("Sample size", "حجم العينة")),
        ("value", yname), ("lcl", L("LCL", "الحد الأدنى")), ("ucl", L("UCL", "الحد الأعلى")), ("signal", L("Signal", "إشارة")),
    ], [{"label": labels[i], "defects": d[i], "n": ns[i] or None, "value": round(y[i], 6), "lcl": round(lcl[i], 6),
         "ucl": round(ucl[i], 6), "signal": L("Yes", "نعم") if i in flagged else ""} for i in range(k)])
    res.chart("main", yname, lambda lang: _control_figure(lang, labels, y, cl, ucl, lcl, flagged, yname[lang]))
    _signals_insights(res, hits, labels, yname)
    if not flagged:
        res.insight("positive", "No special-cause signals: the defect level looks stable over this period.",
                    "لا توجد إشارات لأسباب خاصة؛ يبدو مستوى العيوب مستقرًا خلال هذه الفترة.", key="stable")
    if chart in ("p", "np"):
        res.insight("info", f"Average proportion defective: {cl * 100 if chart == 'p' else pbar * 100:.2f}%.",
                    f"متوسط نسبة المعيب: {cl * 100 if chart == 'p' else pbar * 100:.2f}%.", key="avg")
    if k < 20:
        res.insight("warning", f"Only {k} samples: treat these limits as preliminary (20–25 are recommended).",
                    f"عدد العينات {k} فقط؛ اعتبر هذه الحدود مبدئية (يوصى بـ 20 إلى 25).", key="few_points")
    return res


def run_chart(rows: list[dict], params: dict, ctx: dict) -> Result:
    vals = [r["value"] for r in rows]
    labels = [str(r.get("label") or i + 1) for i, r in enumerate(rows)]
    n = len(vals)
    if n < 8:
        fail("too_few_points", "A run chart needs at least 8 points (15 or more is better).", "يحتاج مخطط التشغيل إلى 8 نقاط على الأقل (ويُفضّل 15 فأكثر).")
    if len(set(vals)) == 1:
        fail("no_variation", "All values are identical.", "جميع القيم متطابقة.")
    med = float(np.median(vals))
    sides = [1 if v > med else -1 for v in vals if v != med]
    useful = len(sides)
    runs = 1 + sum(1 for i in range(1, useful) if sides[i] != sides[i - 1]) if useful else 0
    n1, n2 = sides.count(1), sides.count(-1)
    exp_runs = 2 * n1 * n2 / (n1 + n2) + 1 if n1 and n2 else float(useful)
    var = (2 * n1 * n2 * (2 * n1 * n2 - n1 - n2)) / (((n1 + n2) ** 2) * (n1 + n2 - 1)) if n1 and n2 and n1 + n2 > 1 else 0
    lo, hi = exp_runs - 1.96 * math.sqrt(var), exp_runs + 1.96 * math.sqrt(var)
    # shifts: 6+ consecutive on one side (points on the median skipped)
    shifts, cur, cur_side, start_idx = [], 0, 0, 0
    idx_map = [i for i, v in enumerate(vals) if v != med]
    for j, s in enumerate(sides):
        if s == cur_side:
            cur += 1
        else:
            if cur >= 6:
                shifts.append((idx_map[start_idx], idx_map[j - 1]))
            cur, cur_side, start_idx = 1, s, j
    if cur >= 6:
        shifts.append((idx_map[start_idx], idx_map[useful - 1]))
    trends, t, t_dir, t_start = [], 1, 0, 0
    for i in range(1, n):
        d = (vals[i] > vals[i - 1]) - (vals[i] < vals[i - 1])
        if d == 0:
            continue
        if d == t_dir:
            t += 1
        else:
            if t >= 5:
                trends.append((t_start, i - 1))
            t, t_dir, t_start = 2, d, i - 1
    if t >= 5:
        trends.append((t_start, n - 1))
    res = Result()
    res.metric("points", L("Points", "النقاط"), n)
    res.metric("median", L("Median", "الوسيط"), med, digits=4)
    res.metric("runs", L("Runs about the median", "عدد المسارات حول الوسيط"), runs)
    res.metric("expected_runs", L("Expected runs (random)", "المسارات المتوقعة عشوائيًا"), exp_runs, digits=1)
    res.metric("shifts", L("Shifts (6+ on one side)", "الإزاحات (6+ في جهة واحدة)"), len(shifts))
    res.metric("trends", L("Trends (5+ rising/falling)", "الاتجاهات (5+ صعودًا أو هبوطًا)"), len(trends))
    flagged = {i for a, b in shifts + trends for i in range(a, b + 1)}
    res.table("points", L("Data points", "نقاط البيانات"), [
        ("label", L("Point", "النقطة")), ("value", L("Value", "القيمة")), ("side", L("Side of median", "الجهة من الوسيط")), ("pattern", L("Pattern", "نمط")),
    ], [{"label": labels[i], "value": vals[i], "side": L("Above", "أعلى") if vals[i] > med else L("Below", "أدنى") if vals[i] < med else L("On median", "على الوسيط"),
         "pattern": L("Yes", "نعم") if i in flagged else ""} for i in range(n)])

    def build(lang: str) -> dict:
        data = [F.line(labels, vals, F.tr(lang, "Value", "القيمة"), F.ACCENT, marker_color=[F.AMBER if i in flagged else F.ACCENT for i in range(n)]),
                F.line(labels, [med] * n, F.tr(lang, "Median", "الوسيط"), F.INK, mode="lines", dash="dash", width=1.5)]
        return F.figure(data, F.layout(None, F.tr(lang, "Value", "القيمة"), height=340, x_type="category"))

    res.chart("run", L("Run chart", "مخطط التشغيل"), build)
    if useful >= 10 and not (lo <= runs <= hi):
        few = runs < lo
        res.insight("warning",
                    f"{runs} runs vs about {exp_runs:.0f} expected — {'too few: values cluster, suggesting a shift' if few else 'too many: values alternate, suggesting over-adjustment or mixed streams'}.",
                    f"{runs} مسارًا مقابل نحو {exp_runs:.0f} متوقعًا — {'عدد قليل: القيم متكتلة مما يشير إلى إزاحة' if few else 'عدد كبير: القيم متناوبة مما يشير إلى ضبط زائد أو خلط مصادر'}.", key="runs")
    for a, b in shifts:
        res.insight("warning", f"Shift: points {labels[a]}–{labels[b]} stay on one side of the median.",
                    f"إزاحة: النقاط {labels[a]}–{labels[b]} بقيت في جهة واحدة من الوسيط.", key=f"shift{a}")
    for a, b in trends:
        res.insight("warning", f"Trend: points {labels[a]}–{labels[b]} move steadily in one direction.",
                    f"اتجاه: النقاط {labels[a]}–{labels[b]} تتحرك باستمرار في اتجاه واحد.", key=f"trend{a}")
    if not shifts and not trends and (useful < 10 or lo <= runs <= hi):
        res.insight("positive", "No non-random patterns detected: variation looks like common cause.",
                    "لم تُرصد أنماط غير عشوائية؛ يبدو التباين ناتجًا عن أسباب عامة.", key="random")
    return res


VALUE = Field("value", L("Measured value", "القيمة المقيسة"), "number", aliases=["measurement", "reading", "x", "القياس", "القراءة", "القيمة"])

VARIABLES_SPEC = ToolSpec(
    slug="control-charts-variables",
    columns=[VALUE, Field("subgroup", L("Subgroup", "المجموعة الجزئية"), "string", required=False,
                          aliases=["sample", "batch", "lot", "time", "date", "العينة", "الدفعة", "الوقت", "التاريخ"])],
    params=[
        Field("chart_type", L("Chart type", "نوع المخطط"), "select", required=False, default="auto", options=[
            opt("auto", "Choose automatically", "اختيار تلقائي"), opt("imr", "I-MR (individuals)", "I-MR (قيم فردية)"),
            opt("xbar_r", "X̄-R", "X̄-R"), opt("xbar_s", "X̄-S", "X̄-S")]),
        Field("subgroup_size", L("Subgroup size (if no subgroup column)", "حجم المجموعة (عند عدم وجود عمود المجموعة)"), "integer",
              required=False, min=1, max=25, default=1),
    ],
    min_rows=3,
    run=run_variables,
    example_params={"chart_type": "auto", "subgroup_size": 5},
    example_rows=[{"value": v} for v in [
        10.02, 9.98, 10.01, 10.00, 9.97, 10.03, 10.01, 9.99, 10.02, 10.00, 9.98, 10.00, 10.02, 10.01, 9.99,
        10.01, 10.04, 10.00, 9.98, 10.02, 10.00, 9.99, 10.01, 10.03, 9.98, 10.02, 10.01, 9.99, 10.00, 10.01,
        9.97, 10.00, 10.02, 10.01, 9.99, 10.08, 10.06, 10.09, 10.07, 10.05, 10.01, 9.99, 10.00, 10.02, 9.98,
        10.00, 10.01, 9.99, 10.02, 10.00, 10.01, 9.98, 10.00, 10.03, 9.99, 10.02, 10.00, 9.99, 10.01, 10.00]],
)

ATTRIBUTES_SPEC = ToolSpec(
    slug="control-charts-attributes",
    columns=[
        Field("defects", L("Defects or defectives", "العيوب أو المعيبات"), "number", min=0,
              aliases=["defectives", "count", "nonconforming", "rejects", "العيوب", "المعيبات", "المرفوضات", "العدد"]),
        Field("sample_size", L("Sample size", "حجم العينة"), "number", required=False, min=1,
              aliases=["n", "inspected", "units", "sample", "المفحوص", "عدد الوحدات"]),
        Field("label", L("Sample label", "اسم العينة"), "string", required=False, aliases=["date", "lot", "batch", "day", "التاريخ", "الدفعة", "اليوم"]),
    ],
    params=[Field("chart_type", L("Chart type", "نوع المخطط"), "select", required=False, default="auto", options=[
        opt("auto", "Choose automatically", "اختيار تلقائي"), opt("p", "p chart (proportion defective)", "مخطط p (نسبة المعيب)"),
        opt("np", "np chart (number defective)", "مخطط np (عدد المعيبات)"), opt("c", "c chart (defects per sample)", "مخطط c (عيوب لكل عينة)"),
        opt("u", "u chart (defects per unit)", "مخطط u (عيوب لكل وحدة)")])],
    min_rows=3,
    run=run_attributes,
    example_params={"chart_type": "p"},
    example_rows=[{"label": f"Day {i + 1}", "defects": d, "sample_size": n} for i, (d, n) in enumerate([
        (12, 400), (9, 400), (14, 420), (11, 400), (8, 380), (13, 410), (10, 400), (27, 400), (12, 390), (9, 400),
        (11, 405), (10, 400), (14, 420), (12, 400), (9, 395), (11, 400), (13, 410), (10, 400), (12, 400), (11, 400)])],
)

RUN_SPEC = ToolSpec(
    slug="run-chart",
    columns=[VALUE, Field("label", L("Time / label", "الوقت / التسمية"), "string", required=False,
                          aliases=["time", "date", "week", "day", "period", "التاريخ", "الأسبوع", "اليوم", "الفترة"])],
    min_rows=8,
    run=run_chart,
    example_rows=[{"label": f"W{i + 1}", "value": v} for i, v in enumerate(
        [42, 45, 41, 44, 43, 40, 46, 44, 38, 37, 36, 35, 36, 34, 35, 33, 36, 34, 35, 33])],
)
