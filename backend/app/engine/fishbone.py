"""Fishbone / Ishikawa cause-and-effect diagram (tool 1)."""
from __future__ import annotations

from collections import defaultdict

from . import figures as F
from .base import Field, L, Result, ToolSpec, fail, join_names, opt

CATEGORIES = [
    opt("man", "People", "الأفراد", "man", "manpower", "people", "operator", "personnel", "human", "الإنسان", "العامل", "القوى العاملة", "البشر"),
    opt("machine", "Machine", "الآلة", "machines", "equipment", "tool", "tools", "المعدات", "الآلات", "الماكينة"),
    opt("method", "Method", "الطريقة", "methods", "process", "procedure", "الأسلوب", "الإجراء", "العملية", "الطرق"),
    opt("material", "Material", "المواد", "materials", "raw material", "parts", "الخامات", "المادة", "القطع"),
    opt("measurement", "Measurement", "القياس", "measurements", "inspection", "gauge", "الفحص", "المقاييس", "القياسات"),
    opt("environment", "Environment", "البيئة", "mother nature", "surroundings", "conditions", "الظروف", "المحيط", "بيئة العمل"),
]
CAT_LABEL = {o["value"]: o["label"] for o in CATEGORIES}
ORDER = [o["value"] for o in CATEGORIES]


def run(rows: list[dict], params: dict, ctx: dict) -> Result:
    effect = (params.get("effect") or "").strip()
    if not effect:
        fail("missing_effect", "Describe the effect (the problem at the fish head).", "صِف الأثر (المشكلة في رأس السمكة).", column="effect")
    groups: dict[str, list[dict]] = defaultdict(list)
    seen: set[str] = set()
    dupes: list[str] = []
    for r in rows:
        k = r["cause"].strip().casefold()
        if k in seen:
            dupes.append(r["cause"])
            continue
        seen.add(k)
        groups[r["category"]].append(r)
    total = sum(len(v) for v in groups.values())
    if total < 2:
        fail("too_few_causes", "List at least two different causes.", "أدرج سببين مختلفين على الأقل.", column="cause")
    has_votes = any((r.get("votes") or 0) > 0 for v in groups.values() for r in v)

    res = Result()
    covered = [c for c in ORDER if groups.get(c)]
    empty = [c for c in ORDER if not groups.get(c)]
    res.metric("causes_count", L("Causes listed", "الأسباب المدرجة"), total)
    res.metric("categories_covered", L("Categories covered", "الفئات المغطاة"), len(covered), display=f"{len(covered)} / 6")
    top_cat = max(ORDER, key=lambda c: (len(groups.get(c, [])), -ORDER.index(c)))
    res.metric("top_category", L("Most populated category", "الفئة الأكثر أسبابًا"), top_cat, display=CAT_LABEL[top_cat])

    ranked = sorted((r for v in groups.values() for r in v), key=lambda r: (-(r.get("votes") or 0), r["_row"]))
    table_rows = []
    for c in ORDER:
        for r in groups.get(c, []):
            table_rows.append({"category": CAT_LABEL[c], "cause": r["cause"], "sub_cause": r.get("sub_cause") or "",
                               "votes": r.get("votes") or 0})
    res.table("causes", L("Causes by category", "الأسباب حسب الفئة"), [
        ("category", L("Category", "الفئة")), ("cause", L("Cause", "السبب")),
        ("sub_cause", L("Sub-cause", "السبب الفرعي")), ("votes", L("Votes", "الأصوات")),
    ], table_rows)
    res.table("summary", L("Causes per category", "عدد الأسباب لكل فئة"), [
        ("category", L("Category", "الفئة")), ("count", L("Causes", "الأسباب")),
    ], [{"category": CAT_LABEL[c], "count": len(groups.get(c, []))} for c in ORDER])

    def diagram(lang: str) -> dict:
        rtl = lang == "ar"
        X = (lambda x: 12 - x) if rtl else (lambda x: x)
        anns = []
        shapes = [{"type": "line", "x0": X(0.4), "x1": X(9.6), "y0": 0, "y1": 0, "line": {"color": F.INK, "width": 3}}]
        anns.append(F.node_annotation(X(10.8), 0, F.short(effect, 34).replace(" ", "<br>", 2) if len(effect) > 18 else effect,
                                      border=F.ACCENT, bg="#EAF3ED", size=12))
        slots = [(2.6, 1), (5.6, 1), (8.6, 1), (2.6, -1), (5.6, -1), (8.6, -1)]
        for (xe, side), cat in zip(slots, ORDER):
            xs = xe - 2.2
            ys = 5.0 * side
            shapes.append({"type": "line", "x0": X(xs), "y0": ys, "x1": X(xe), "y1": 0, "line": {"color": F.ACCENT, "width": 2}})
            anns.append({"x": X(xs), "y": ys + 0.55 * side, "text": f"<b>{CAT_LABEL[cat][lang]}</b>", "showarrow": False,
                         "font": {"size": 13, "color": F.ACCENT}, "xref": "x", "yref": "y"})
            items = groups.get(cat, [])
            shown = items[:6]
            for i, r in enumerate(shown):
                t = (i + 1) / (len(shown) + 1)
                px, py = xs + 2.2 * t, ys * (1 - t)
                shapes.append({"type": "line", "x0": X(px - 0.5), "y0": py, "x1": X(px), "y1": py, "line": {"color": F.MUTED, "width": 1}})
                label = F.short(r["cause"], 24) + (f" ({r['votes']:g})" if has_votes and r.get("votes") else "")
                anns.append({"x": X(px - 0.55), "y": py, "text": label, "showarrow": False, "xanchor": "left" if rtl else "right",
                             "font": {"size": 10, "color": F.INK}, "xref": "x", "yref": "y"})
            if len(items) > 6:
                anns.append({"x": X(xs + 0.2), "y": ys * 0.12, "text": F.tr(lang, f"+{len(items) - 6} more", f"+{len(items) - 6} أخرى"),
                             "showarrow": False, "font": {"size": 10, "color": F.MUTED}, "xref": "x", "yref": "y"})
        lay = F.blank_layout(height=520, x_range=[-0.6, 12.6], y_range=[-6.2, 6.2])
        lay["shapes"] = shapes
        lay["annotations"] = anns
        return F.figure([{"type": "scatter", "mode": "markers", "x": [X(0.4)], "y": [0], "marker": {"size": 1, "color": "#FFFFFF"},
                          "hoverinfo": "skip", "name": ""}], lay)

    res.chart("fishbone", L("Cause-and-effect diagram", "مخطط السبب والأثر"), diagram)

    def counts(lang: str) -> dict:
        return F.figure([F.bar([CAT_LABEL[c][lang] for c in ORDER], [len(groups.get(c, [])) for c in ORDER],
                               F.tr(lang, "Causes", "الأسباب"), [F.ACCENT if groups.get(c) else F.NEUTRAL for c in ORDER])],
                        F.layout(None, F.tr(lang, "Causes", "الأسباب"), legend=False, height=300))

    res.chart("category_counts", L("Causes per category", "عدد الأسباب لكل فئة"), counts)

    if empty:
        res.insight("warning",
                    f"No causes yet under {join_names([CAT_LABEL[c]['en'] for c in empty], 'en')}. Check these categories with the team before concluding.",
                    f"لا توجد أسباب بعد ضمن {join_names([CAT_LABEL[c]['ar'] for c in empty], 'ar')}. راجع هذه الفئات مع الفريق قبل الوصول إلى استنتاج.",
                    key="empty_categories")
    res.insight("info",
                f"{CAT_LABEL[top_cat]['en']} holds the most causes ({len(groups[top_cat])} of {total}).",
                f"تضم فئة {CAT_LABEL[top_cat]['ar']} أكبر عدد من الأسباب ({len(groups[top_cat])} من {total}).", key="top_category")
    if has_votes:
        top = [r for r in ranked if (r.get("votes") or 0) > 0][:3]
        res.insight("critical",
                    f"Team votes point to: {join_names([r['cause'] for r in top], 'en')}. Verify these with data (e.g. 5 Whys or a check sheet).",
                    f"تشير أصوات الفريق إلى: {join_names([r['cause'] for r in top], 'ar')}. تحقّق منها بالبيانات (مثل الأسباب الخمسة أو ورقة التحقق).",
                    key="top_votes")
    else:
        res.insight("info", "Add team votes to highlight the most likely causes.", "أضف أصوات الفريق لإبراز الأسباب الأكثر احتمالًا.", key="no_votes")
    if dupes:
        res.insight("warning", f"Duplicate causes were ignored: {join_names(dupes, 'en')}.", f"تم تجاهل الأسباب المكررة: {join_names(dupes, 'ar')}.", key="duplicates")
    return res


SPEC = ToolSpec(
    slug="fishbone",
    columns=[
        Field("cause", L("Cause", "السبب"), "string", aliases=["possible cause", "root cause", "factor", "السبب المحتمل", "العامل"]),
        Field("category", L("Category (6M)", "الفئة (6M)"), "select", options=CATEGORIES, aliases=["6m", "group", "bone", "المجموعة", "الفرع"]),
        Field("sub_cause", L("Sub-cause", "السبب الفرعي"), "string", required=False, aliases=["detail", "sub cause", "التفصيل"]),
        Field("votes", L("Votes", "الأصوات"), "number", required=False, min=0, aliases=["score", "vote", "weight", "التصويت", "الدرجة"]),
    ],
    params=[Field("effect", L("Effect (problem)", "الأثر (المشكلة)"), "text", aliases=["problem", "effect"],
                  help=L("The problem written at the head of the fish.", "المشكلة التي تُكتب في رأس السمكة."))],
    min_rows=2,
    run=run,
    engine_kind="worksheet",
    example_params={"effect": "Paint scratches on door panels"},
    example_rows=[
        {"cause": "New operators not trained on handling", "category": "People", "sub_cause": "No handling instruction", "votes": 5},
        {"cause": "Rushing at shift end", "category": "People", "votes": 2},
        {"cause": "Worn conveyor guides", "category": "Machine", "sub_cause": "Metal edges exposed", "votes": 6},
        {"cause": "Robot gripper pads damaged", "category": "Machine", "votes": 3},
        {"cause": "Parts stacked without separators", "category": "Method", "votes": 7},
        {"cause": "Thin clear-coat from supplier", "category": "Material", "votes": 2},
        {"cause": "Inspection light too dim", "category": "Measurement", "votes": 1},
        {"cause": "Dust in paint booth", "category": "Environment", "votes": 3},
    ],
)
