"""Pareto analysis (tool 2)."""
from __future__ import annotations

import re

from . import figures as F
from .base import Field, L, Result, ToolSpec, ValidationFailed, err, fmt, join_names, pct

GOLDEN_ROWS = [
    {"category": "Scratches", "count": 330},
    {"category": "Dents", "count": 260},
    {"category": "Mislabels", "count": 170},
    {"category": "Burrs", "count": 55},
    {"category": "Dimensional out of tolerance", "count": 40},
    {"category": "Discoloration", "count": 30},
    {"category": "Short shots", "count": 24},
    {"category": "Flash", "count": 18},
    {"category": "Contamination", "count": 14},
    {"category": "Warpage", "count": 9},
]

_OTHER = re.compile(r"^(other|others|misc|miscellaneous|أخرى|اخرى|متفرقات|غير ذلك)$", re.I)


def _key(name: str) -> str:
    return re.sub(r"\s+", " ", name.strip()).casefold()


def compute(rows: list[dict], threshold: float = 80.0) -> dict:
    """Pure Pareto computation; raises ValidationFailed on unusable data."""
    errors = []
    merged: dict[str, dict] = {}
    duplicates: set[str] = set()
    for r in rows:
        count = r["count"]
        if count < 0:
            errors.append(err("negative_count", f"Counts cannot be negative (got {fmt(count)}).",
                              f"لا يمكن أن يكون العدد سالبًا (القيمة {fmt(count)}).", row=r["_row"], column="count"))
            continue
        k = _key(r["category"])
        if k in merged:
            merged[k]["count"] += count
            duplicates.add(merged[k]["category"])
        else:
            merged[k] = {"category": re.sub(r"\s+", " ", r["category"].strip()), "count": count, "order": len(merged)}
    if errors:
        raise ValidationFailed(errors)
    items = list(merged.values())
    total = sum(i["count"] for i in items)
    if not items:
        raise ValidationFailed([err("no_rows", "No categories were provided.", "لم تُدخل أي فئات.")])
    if total <= 0:
        raise ValidationFailed([err("all_zero", "All counts are zero — there is nothing to rank.",
                                    "جميع الأعداد تساوي صفرًا، فلا يوجد ما يمكن ترتيبه.", column="count")])
    if len(items) < 2:
        raise ValidationFailed([err("too_few_categories", "A Pareto chart needs at least 2 different categories.",
                                    "يحتاج مخطط باريتو إلى فئتين مختلفتين على الأقل.", column="category")])
    items.sort(key=lambda i: (-i["count"], i["order"]))
    cum = 0.0
    table = []
    vital_few = None
    for rank, item in enumerate(items, start=1):
        cum += item["count"]
        cum_pct = cum / total * 100
        share = item["count"] / total * 100
        if vital_few is None and round(cum_pct, 9) >= threshold:
            vital_few = rank
        table.append({"rank": rank, "category": item["category"], "count": item["count"],
                      "pct": round(share, 2), "cum_count": cum, "cum_pct": round(cum_pct, 2)})
    vital_few = vital_few or len(items)
    for row in table:
        row["vital"] = row["rank"] <= vital_few
    return {
        "rows": table,
        "total": total,
        "categories_count": len(items),
        "vital_few_count": vital_few,
        "vital_few_share_pct": round(table[vital_few - 1]["cum_pct"], 2),
        "top_share_pct": round(items[0]["count"] / total * 100, 1),
        "duplicates": sorted(duplicates),
    }


def run(rows: list[dict], params: dict, ctx: dict) -> Result:
    threshold = float(params.get("threshold") or 80)
    out = compute(rows, threshold)
    res = Result()
    t = out["rows"]
    res.metric("categories_count", L("Categories", "عدد الفئات"), out["categories_count"])
    res.metric("total", L("Total occurrences", "إجمالي التكرارات"), out["total"])
    res.metric("vital_few_count", L("Vital few", "الفئات الحرجة القليلة"), out["vital_few_count"])
    res.metric("vital_few_share_pct", L("Share of the vital few", "حصة الفئات الحرجة"), out["vital_few_share_pct"], "%", 1,
               display=pct(out["vital_few_share_pct"]))
    res.metric("top_share_pct", L("Share of the top category", "حصة الفئة الأولى"), out["top_share_pct"], "%", 1,
               display=pct(out["top_share_pct"]))
    res.metric("threshold", L("Cut-off line", "خط القطع"), threshold, "%", 0, display=pct(threshold, 0))

    res.table("pareto", L("Ranked categories", "الفئات مرتبة"), [
        ("rank", L("Rank", "الترتيب")), ("category", L("Category", "الفئة")), ("count", L("Count", "العدد")),
        ("pct", L("Share %", "النسبة %")), ("cum_count", L("Cumulative count", "العدد التراكمي")),
        ("cum_pct", L("Cumulative %", "النسبة التراكمية %")), ("vital", L("Vital few", "ضمن الحرجة")),
    ], [{**r, "vital": L("Yes", "نعم") if r["vital"] else L("No", "لا")} for r in t])

    cats = [r["category"] for r in t]

    def build(lang: str) -> dict:
        colors = [F.ACCENT if r["vital"] else F.NEUTRAL for r in t]
        data = [
            F.bar(cats, [r["count"] for r in t], F.tr(lang, "Count", "العدد"), colors,
                  hover="%{x}: %{y}<extra></extra>"),
            F.line(cats, [r["cum_pct"] for r in t], F.tr(lang, "Cumulative %", "النسبة التراكمية %"), F.INK, yaxis="y2",
                   hover="%{x}: %{y:.1f}%<extra></extra>"),
        ]
        lay = F.layout(None, F.tr(lang, "Count", "العدد"), F.tr(lang, "Cumulative %", "النسبة التراكمية %"),
                       y2_range=[0, 105], x_tickangle=-30 if len(cats) > 6 else None)
        F.with_lines(lay, F.hline(threshold, F.AMBER, f"{threshold:g}%", yref="y2"))
        return F.figure(data, lay)

    res.chart("pareto", L("Pareto chart", "مخطط باريتو"), build)

    vf = out["vital_few_count"]
    names = cats[:vf]
    res.insight("critical" if vf <= max(2, len(cats) // 3) else "info",
                f"{vf} of {len(cats)} categories ({join_names(names, 'en')}) account for {pct(out['vital_few_share_pct'])} of {fmt(out['total'])} occurrences.",
                f"{vf} من أصل {len(cats)} فئات ({join_names(names, 'ar')}) تمثل {pct(out['vital_few_share_pct'])} من إجمالي {fmt(out['total'])} حالة.",
                key="vital_few")
    res.insight("info",
                f"\"{cats[0]}\" alone is {pct(out['top_share_pct'])} of the total — it is the first candidate for root-cause work.",
                f"تمثل \"{cats[0]}\" وحدها {pct(out['top_share_pct'])} من الإجمالي، وهي المرشح الأول لتحليل السبب الجذري.",
                key="top_category")
    if vf / len(cats) > 0.6:
        res.insight("warning",
                    "There is no strong Pareto effect: most categories are needed to reach the cut-off. Consider re-grouping categories or weighting them by cost.",
                    "لا يظهر أثر باريتو واضح، إذ تلزم معظم الفئات للوصول إلى خط القطع. فكّر في إعادة تجميع الفئات أو ترجيحها بالتكلفة.",
                    key="flat")
    for r in t:
        if _OTHER.match(r["category"].strip()) and r["pct"] > 10:
            res.insight("warning",
                        f"\"{r['category']}\" holds {pct(r['pct'])} — break it down so it does not hide a real cause.",
                        f"تستحوذ \"{r['category']}\" على {pct(r['pct'])}؛ قسّمها إلى فئات أدق حتى لا تُخفي سببًا حقيقيًا.",
                        key="other_bucket")
    if out["duplicates"]:
        res.insight("warning",
                    f"Repeated categories were combined: {join_names(out['duplicates'], 'en')}.",
                    f"تم دمج الفئات المكررة: {join_names(out['duplicates'], 'ar')}.", key="duplicates")
    return res


SPEC = ToolSpec(
    slug="pareto",
    columns=[
        Field("category", L("Category", "الفئة"), "string",
              aliases=["defect", "defect type", "type", "cause", "reason", "item", "name", "problem", "العيب", "نوع العيب", "السبب", "البند", "الاسم", "المشكلة"]),
        Field("count", L("Count", "العدد"), "number", min=None,
              aliases=["frequency", "freq", "qty", "quantity", "occurrences", "total", "value", "التكرار", "الكمية", "عدد", "القيمة", "المجموع"]),
    ],
    params=[Field("threshold", L("Cut-off line (%)", "خط القطع (%)"), "number", required=False, min=50, max=95, default=80,
                  help=L("Categories up to this cumulative share are the vital few.", "الفئات حتى هذه النسبة التراكمية هي الفئات الحرجة القليلة."))],
    min_rows=2,
    run=run,
    example_rows=GOLDEN_ROWS,
    example_params={"threshold": 80},
)
