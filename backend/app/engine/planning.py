"""Planning, management and customer tools: check sheet (3), interrelationship digraph (18), tree (19),
matrix (20), prioritization matrix (21), arrow diagram / CPM (23), benchmarking (29), VOC survey (30),
Kano (31), QFD (42)."""
from __future__ import annotations

import math
import re
from collections import OrderedDict, defaultdict

from . import figures as F
from .base import Field, L, Result, ToolSpec, ValidationFailed, err, fail, fmt, join_names, opt, pct


# --------------------------------------------------------------------------- check sheet

def run_checksheet(rows, params, ctx) -> Result:
    cats: OrderedDict[str, str] = OrderedDict()
    periods: OrderedDict[str, str] = OrderedDict()
    grid: dict[tuple[str, str], float] = defaultdict(float)
    for r in rows:
        if r["count"] < 0:
            raise ValidationFailed([err("negative_count", "Counts cannot be negative.", "لا يمكن أن يكون العدد سالبًا.", row=r["_row"], column="count")])
        ck = r["category"].strip().casefold()
        cats.setdefault(ck, r["category"].strip())
        pk = (r.get("period") or "").strip() or "—"
        periods.setdefault(pk, pk)
        grid[(ck, pk)] += r["count"]
    total = sum(grid.values())
    if total <= 0:
        fail("all_zero", "All tallies are zero.", "جميع العلامات تساوي صفرًا.", column="count")
    cat_tot = {c: sum(grid[(c, p)] for p in periods) for c in cats}
    per_tot = {p: sum(grid[(c, p)] for c in cats) for p in periods}
    order = sorted(cats, key=lambda c: -cat_tot[c])
    res = Result()
    res.metric("total", L("Total tallies", "إجمالي العلامات"), total)
    res.metric("categories", L("Categories", "الفئات"), len(cats))
    res.metric("periods", L("Periods", "الفترات"), len(periods))
    res.metric("top_category", L("Most frequent", "الأكثر تكرارًا"), cats[order[0]], display=cats[order[0]])
    cols = [("category", L("Category", "الفئة"))] + [(f"p{i}", L(p, p)) for i, p in enumerate(periods)] + [("total", L("Total", "الإجمالي")), ("pct", L("Share %", "النسبة %"))]
    trows = [{"category": cats[c], **{f"p{i}": grid[(c, p)] for i, p in enumerate(periods)}, "total": cat_tot[c], "pct": round(cat_tot[c] / total * 100, 2)} for c in order]
    trows.append({"category": L("Total", "الإجمالي"), **{f"p{i}": per_tot[p] for i, p in enumerate(periods)}, "total": total, "pct": 100.0})
    res.table("tally", L("Check sheet", "ورقة التحقق"), cols, trows)

    def stacked(lang):
        data = [F.bar([cats[c] for c in order], [grid[(c, p)] for c in order], p if p != "—" else F.tr(lang, "Count", "العدد"), F.SERIES[i % 8]) for i, p in enumerate(periods)]
        return F.figure(data, F.layout(None, F.tr(lang, "Count", "العدد"), height=360, barmode="stack", legend=len(periods) > 1))

    res.chart("tally", L("Tallies by category", "العلامات حسب الفئة"), stacked)
    if len(periods) > 1:
        res.chart("heatmap", L("Category × period", "الفئة × الفترة"), lambda lang: F.figure(
            [F.heatmap([[grid[(c, p)] for p in periods] for c in order], list(periods), [cats[c] for c in order], "tally",
                       text=[[fmt(grid[(c, p)]) for p in periods] for c in order])],
            F.layout(None, None, height=max(280, 40 * len(order) + 120), legend=False, x_type="category", y_type="category")))
    res.insight("info", f"\"{cats[order[0]]}\" is the most frequent ({pct(cat_tot[order[0]] / total * 100)} of {fmt(total)}).",
                f"\"{cats[order[0]]}\" هي الأكثر تكرارًا ({pct(cat_tot[order[0]] / total * 100)} من {fmt(total)}).", key="top")
    if len(periods) > 1:
        peak = max(periods, key=lambda p: per_tot[p])
        mean = total / len(periods)
        if per_tot[peak] > 1.5 * mean:
            res.insight("warning", f"{peak} has {per_tot[peak] / mean:.1f}× the average count — check what was different then.",
                        f"سجّلت الفترة {peak} {per_tot[peak] / mean:.1f} ضعف المتوسط؛ تحقّق مما كان مختلفًا آنذاك.", key="peak")
    res.insight("info", "Next step: rank these categories with a Pareto chart.", "الخطوة التالية: رتّب هذه الفئات بمخطط باريتو.", key="next")
    return res


CHECKSHEET_SPEC = ToolSpec("checksheets", [
    Field("category", L("Category / defect", "الفئة / العيب"), "string", aliases=["defect", "type", "item", "event", "العيب", "النوع", "البند"]),
    Field("period", L("Period / location (optional)", "الفترة / الموقع (اختياري)"), "string", required=False,
          aliases=["day", "date", "shift", "week", "location", "اليوم", "التاريخ", "الوردية", "الأسبوع", "الموقع"]),
    Field("count", L("Tally", "العدد"), "number", aliases=["tally", "count", "marks", "frequency", "التكرار", "العلامات"]),
], run_checksheet, min_rows=1, example_rows=[
    {"category": c, "period": d, "count": n} for c, vals in [("Scratch", [12, 9, 15, 11, 14]), ("Dent", [7, 8, 6, 9, 5]), ("Missing label", [3, 2, 9, 2, 3]), ("Burr", [2, 1, 2, 3, 1])]
    for d, n in zip(["Mon", "Tue", "Wed", "Thu", "Fri"], vals)])


# --------------------------------------------------------------------------- prioritization matrix

def run_prioritization(rows, params, ctx) -> Result:
    weights: OrderedDict[str, float] = OrderedDict()
    scores: dict[tuple[str, str], float] = {}
    options: OrderedDict[str, str] = OrderedDict()
    conflicts = set()
    for r in rows:
        ck = r["criterion"].strip()
        if ck in weights and abs(weights[ck] - r["weight"]) > 1e-9:
            conflicts.add(ck)
        weights.setdefault(ck, r["weight"])
        options.setdefault(r["option"].strip(), r["option"].strip())
        scores[(r["option"].strip(), ck)] = r["score"]
    wsum = sum(weights.values())
    if wsum <= 0:
        fail("zero_weights", "All criterion weights are zero.", "جميع أوزان المعايير تساوي صفرًا.", column="weight")
    if len(options) < 2:
        fail("too_few_options", "Compare at least 2 options.", "قارن خيارين على الأقل.", column="option")
    missing = [(o, c) for o in options for c in weights if (o, c) not in scores]
    if missing:
        o, c = missing[0]
        fail("missing_score", f"\"{o}\" has no score for \"{c}\" ({len(missing)} missing score(s) in total).",
             f"لا توجد درجة للخيار \"{o}\" في المعيار \"{c}\" (إجمالي الدرجات الناقصة {len(missing)}).", column="score")
    totals = {o: sum(scores[(o, c)] * w for c, w in weights.items()) / wsum for o in options}
    ranked = sorted(options, key=lambda o: -totals[o])
    res = Result()
    res.metric("options", L("Options", "الخيارات"), len(options))
    res.metric("criteria", L("Criteria", "المعايير"), len(weights))
    res.metric("best_option", L("Top option", "الخيار الأفضل"), ranked[0], display=ranked[0])
    res.metric("best_score", L("Top weighted score", "أعلى درجة مرجحة"), totals[ranked[0]], digits=2)
    res.metric("margin", L("Lead over second", "الفارق عن الثاني"), totals[ranked[0]] - totals[ranked[1]], digits=2)
    crit = list(weights)
    res.table("matrix", L("Weighted scores", "الدرجات المرجحة"), [("rank", L("Rank", "الترتيب")), ("option", L("Option", "الخيار"))] +
              [(f"c{i}", L(f"{c} (w {fmt(weights[c])})", f"{c} (الوزن {fmt(weights[c])})")) for i, c in enumerate(crit)] + [("total", L("Weighted score", "الدرجة المرجحة"))],
              [{"rank": i + 1, "option": o, **{f"c{j}": scores[(o, c)] for j, c in enumerate(crit)}, "total": round(totals[o], 3)} for i, o in enumerate(ranked)])
    res.chart("ranking", L("Weighted score by option", "الدرجة المرجحة لكل خيار"), lambda lang: F.figure(
        [F.bar([totals[o] for o in reversed(ranked)], list(reversed(ranked)), F.tr(lang, "Weighted score", "الدرجة المرجحة"),
               [F.ACCENT if o == ranked[0] else F.NEUTRAL for o in reversed(ranked)], orientation="h")],
        F.layout(F.tr(lang, "Weighted score", "الدرجة المرجحة"), None, height=max(260, 50 * len(ranked) + 100), legend=False)))
    res.chart("heatmap", L("Scores by criterion", "الدرجات حسب المعيار"), lambda lang: F.figure(
        [F.heatmap([[scores[(o, c)] for c in crit] for o in ranked], crit, ranked, "score", text=[[fmt(scores[(o, c)]) for c in crit] for o in ranked])],
        F.layout(None, None, height=max(260, 50 * len(ranked) + 120), legend=False, x_type="category", y_type="category")))
    gap = totals[ranked[0]] - totals[ranked[1]]
    res.insight("critical", f"\"{ranked[0]}\" ranks first with {totals[ranked[0]]:.2f}, ahead of \"{ranked[1]}\" ({totals[ranked[1]]:.2f}).",
                f"يأتي \"{ranked[0]}\" أولًا بدرجة {totals[ranked[0]]:.2f}، متقدمًا على \"{ranked[1]}\" ({totals[ranked[1]]:.2f}).", key="top")
    spread = max(max(scores.values()) - min(scores.values()), 1e-9)
    if gap < 0.05 * spread:
        res.insight("warning", "The top two options are almost tied — test how sensitive the result is to the weights before deciding.",
                    "الخياران الأولان متقاربان جدًا؛ اختبر حساسية النتيجة للأوزان قبل اتخاذ القرار.", key="tie")
    heavy = max(weights, key=weights.get)
    res.insight("info", f"Heaviest criterion: \"{heavy}\" ({weights[heavy] / wsum * 100:.0f}% of total weight).", f"المعيار الأثقل: \"{heavy}\" ({weights[heavy] / wsum * 100:.0f}% من إجمالي الأوزان).", key="weight")
    if conflicts:
        res.insight("warning", f"Different weights were entered for {join_names(sorted(conflicts), 'en')}; the first one was used.",
                    f"أُدخلت أوزان مختلفة للمعايير {join_names(sorted(conflicts), 'ar')}؛ تم اعتماد الوزن الأول.", key="conflict")
    return res


PRIORITIZATION_SPEC = ToolSpec("prioritization-matrix", [
    Field("option", L("Option", "الخيار"), "string", aliases=["alternative", "project", "solution", "البديل", "المشروع", "الحل"]),
    Field("criterion", L("Criterion", "المعيار"), "string", aliases=["criteria", "factor", "المعايير", "العامل"]),
    Field("weight", L("Criterion weight", "وزن المعيار"), "number", min=0, aliases=["importance", "w", "الوزن", "الأهمية"]),
    Field("score", L("Score", "الدرجة"), "number", aliases=["rating", "value", "التقييم"]),
], run_prioritization, min_rows=4, example_rows=[
    {"option": o, "criterion": c, "weight": w, "score": s}
    for o, ss in [("Automate inspection", [9, 3, 6, 4]), ("Retrain operators", [5, 9, 8, 9]), ("Redesign fixture", [8, 5, 5, 6])]
    for (c, w), s in zip([("Impact on defects", 5), ("Cost (high score = cheap)", 3), ("Speed to implement", 2), ("Team support", 1)], ss)])


# --------------------------------------------------------------------------- arrow diagram / CPM

_SPLIT = re.compile(r"[,;،؛\s]+")


def run_cpm(rows, params, ctx) -> Result:
    acts: OrderedDict[str, dict] = OrderedDict()
    for r in rows:
        aid = r["id"].strip()
        if aid in acts:
            raise ValidationFailed([err("duplicate_id", f"Activity ID \"{aid}\" is used twice.", f"معرّف النشاط \"{aid}\" مستخدم مرتين.", row=r["_row"], column="id")])
        preds = [p for p in _SPLIT.split(r.get("predecessors") or "") if p and p != "-"]
        acts[aid] = {**r, "preds": preds}
    errors = []
    for aid, a in acts.items():
        for p in a["preds"]:
            if p not in acts:
                errors.append(err("unknown_predecessor", f"\"{aid}\" depends on \"{p}\", which does not exist.", f"النشاط \"{aid}\" يعتمد على \"{p}\" وهو غير موجود.", row=a["_row"], column="predecessors"))
            if p == aid:
                errors.append(err("self_dependency", f"\"{aid}\" cannot depend on itself.", f"لا يمكن أن يعتمد النشاط \"{aid}\" على نفسه.", row=a["_row"], column="predecessors"))
    if errors:
        raise ValidationFailed(errors)
    indeg = {a: len(v["preds"]) for a, v in acts.items()}
    succ = defaultdict(list)
    for a, v in acts.items():
        for p in v["preds"]:
            succ[p].append(a)
    queue = [a for a in acts if indeg[a] == 0]
    topo = []
    while queue:
        a = queue.pop(0)
        topo.append(a)
        for s in succ[a]:
            indeg[s] -= 1
            if indeg[s] == 0:
                queue.append(s)
    if len(topo) != len(acts):
        loop = [a for a in acts if a not in topo]
        fail("cycle", f"The dependencies form a loop: {', '.join(loop[:6])}.", f"الاعتماديات تشكل حلقة: {'، '.join(loop[:6])}.", column="predecessors")
    es, ef = {}, {}
    for a in topo:
        es[a] = max((ef[p] for p in acts[a]["preds"]), default=0.0)
        ef[a] = es[a] + acts[a]["duration"]
    project = max(ef.values())
    lf, ls = {}, {}
    for a in reversed(topo):
        lf[a] = min((ls[s] for s in succ[a]), default=project)
        ls[a] = lf[a] - acts[a]["duration"]
    slack = {a: ls[a] - es[a] for a in acts}
    critical = [a for a in topo if abs(slack[a]) < 1e-9]
    unit = params.get("unit") or "days"
    res = Result()
    res.metric("project_duration", L("Project duration", "مدة المشروع"), project, unit, 1)
    res.metric("activities", L("Activities", "الأنشطة"), len(acts))
    res.metric("critical_count", L("Critical activities", "الأنشطة الحرجة"), len(critical))
    res.metric("critical_path", L("Critical path", "المسار الحرج"), " → ".join(critical), display=" → ".join(critical))
    res.table("schedule", L("Schedule", "الجدول الزمني"), [
        ("id", L("ID", "المعرّف")), ("name", L("Activity", "النشاط")), ("duration", L("Duration", "المدة")), ("predecessors", L("Depends on", "يعتمد على")),
        ("es", L("Earliest start", "أبكر بدء")), ("ef", L("Earliest finish", "أبكر انتهاء")), ("ls", L("Latest start", "أخر بدء")), ("lf", L("Latest finish", "أخر انتهاء")),
        ("slack", L("Float", "الفائض")), ("critical", L("Critical", "حرج")),
    ], [{"id": a, "name": acts[a].get("name") or "", "duration": acts[a]["duration"], "predecessors": ", ".join(acts[a]["preds"]), "es": es[a], "ef": ef[a],
         "ls": ls[a], "lf": lf[a], "slack": round(slack[a], 6), "critical": L("Yes", "نعم") if a in critical else ""} for a in topo])

    def gantt(lang):
        ids = list(reversed(topo))
        labels = [f"{a} {F.short(acts[a].get('name') or '', 22)}".strip() for a in ids]
        data = [F.bar([acts[a]["duration"] for a in ids], labels, F.tr(lang, "Activity", "النشاط"), [F.DANGER if a in critical else F.ACCENT for a in ids],
                      orientation="h", base=[es[a] for a in ids]),
                F.bar([slack[a] for a in ids], labels, F.tr(lang, "Float", "الفائض"), "rgba(169,181,173,0.45)", orientation="h", base=[ef[a] for a in ids])]
        return F.figure(data, F.layout(F.tr(lang, f"Time ({unit})", f"الزمن ({unit})"), None, height=max(300, 34 * len(ids) + 110), barmode="overlay"))

    res.chart("gantt", L("Schedule (critical path in red)", "الجدول الزمني (المسار الحرج بالأحمر)"), gantt)
    res.insight("critical", f"The project takes {fmt(project)} {unit}. Critical path: {' → '.join(critical)} — any delay here delays the finish.",
                f"يستغرق المشروع {fmt(project)} {unit}. المسار الحرج: {' ← '.join(critical)}؛ أي تأخير فيه يؤخر الانتهاء.", key="critical")
    flex = max(acts, key=lambda a: slack[a])
    if slack[flex] > 0:
        res.insight("info", f"Most float: {flex} ({fmt(slack[flex])} {unit}) — resources can be borrowed from here.",
                    f"أكبر فائض: {flex} ({fmt(slack[flex])} {unit})؛ يمكن نقل الموارد منه.", key="float")
    longest = max(critical, key=lambda a: acts[a]["duration"])
    res.insight("info", f"Longest critical activity: {longest} ({fmt(acts[longest]['duration'])} {unit}) — the best target for crashing.",
                f"أطول نشاط حرج: {longest} ({fmt(acts[longest]['duration'])} {unit})؛ وهو أفضل هدف للتسريع.", key="crash")
    return res


CPM_SPEC = ToolSpec("arrow-diagram", [
    Field("id", L("Activity ID", "معرّف النشاط"), "string", aliases=["activity", "code", "task id", "النشاط", "الرمز"]),
    Field("name", L("Activity name", "اسم النشاط"), "string", required=False, aliases=["description", "task", "الوصف", "المهمة"]),
    Field("duration", L("Duration", "المدة"), "number", min=0, aliases=["days", "time", "المدة", "الأيام"]),
    Field("predecessors", L("Depends on (IDs)", "يعتمد على (المعرّفات)"), "string", required=False, aliases=["predecessor", "after", "dependencies", "السابق", "الاعتماديات"]),
], run_cpm, params=[Field("unit", L("Time unit", "وحدة الزمن"), "string", required=False, default="days")], min_rows=2,
    example_params={"unit": "days"}, example_rows=[
        {"id": "A", "name": "Define requirements", "duration": 3, "predecessors": ""},
        {"id": "B", "name": "Design fixture", "duration": 5, "predecessors": "A"},
        {"id": "C", "name": "Order materials", "duration": 4, "predecessors": "A"},
        {"id": "D", "name": "Build fixture", "duration": 6, "predecessors": "B, C"},
        {"id": "E", "name": "Write work instruction", "duration": 2, "predecessors": "B"},
        {"id": "F", "name": "Trial run", "duration": 2, "predecessors": "D, E"},
        {"id": "G", "name": "Train operators", "duration": 3, "predecessors": "E"},
        {"id": "H", "name": "Release to production", "duration": 1, "predecessors": "F, G"},
    ])


# --------------------------------------------------------------------------- QFD and matrix diagram

REL = [opt("9", "Strong (9)", "قوية (9)", "strong", "●", "s", "قوي", "قوية"), opt("3", "Medium (3)", "متوسطة (3)", "medium", "○", "m", "متوسط", "متوسطة"),
       opt("1", "Weak (1)", "ضعيفة (1)", "weak", "△", "▲", "w", "ضعيف", "ضعيفة"), opt("0", "None (0)", "لا توجد (0)", "none", "-", "لا يوجد")]


def run_qfd(rows, params, ctx) -> Result:
    req_imp: OrderedDict[str, float] = OrderedDict()
    chars: OrderedDict[str, None] = OrderedDict()
    rel: dict[tuple[str, str], float] = {}
    for r in rows:
        req_imp.setdefault(r["requirement"].strip(), r["importance"])
        chars.setdefault(r["characteristic"].strip(), None)
        rel[(r["requirement"].strip(), r["characteristic"].strip())] = float(r["relationship"])
    tech = {c: sum(req_imp[q] * rel.get((q, c), 0) for q in req_imp) for c in chars}
    tot = sum(tech.values())
    if tot <= 0:
        fail("no_relationships", "No relationships were entered, so technical priorities cannot be computed.", "لم تُدخل أي علاقات، فلا يمكن حساب الأولويات الفنية.", column="relationship")
    ranked = sorted(chars, key=lambda c: -tech[c])
    res = Result()
    res.metric("requirements", L("Customer requirements", "متطلبات العميل"), len(req_imp))
    res.metric("characteristics", L("Technical characteristics", "الخصائص الفنية"), len(chars))
    res.metric("top_characteristic", L("Top technical priority", "أعلى أولوية فنية"), ranked[0], display=ranked[0])
    res.metric("top_share_pct", L("Share of top priority", "حصة الأولوية الأولى"), tech[ranked[0]] / tot * 100, "%", 1, display=pct(tech[ranked[0]] / tot * 100))
    res.table("priorities", L("Technical priorities", "الأولويات الفنية"), [
        ("rank", L("Rank", "الترتيب")), ("characteristic", L("Technical characteristic", "الخاصية الفنية")), ("score", L("Absolute importance", "الأهمية المطلقة")), ("pct", L("Relative %", "النسبة %")),
    ], [{"rank": i + 1, "characteristic": c, "score": tech[c], "pct": round(tech[c] / tot * 100, 2)} for i, c in enumerate(ranked)])
    reqs = list(req_imp)
    res.table("matrix", L("Relationship matrix", "مصفوفة العلاقات"), [("requirement", L("Requirement (importance)", "المتطلب (الأهمية)"))] + [(f"c{i}", L(c, c)) for i, c in enumerate(chars)],
              [{"requirement": f"{q} ({fmt(req_imp[q])})", **{f"c{i}": rel.get((q, c), 0) or None for i, c in enumerate(chars)}} for q in reqs])
    res.chart("priorities", L("Technical priorities", "الأولويات الفنية"), lambda lang: F.figure(
        [F.bar(ranked, [round(tech[c] / tot * 100, 2) for c in ranked], "%", F.ACCENT)], F.layout(None, F.tr(lang, "Relative importance %", "الأهمية النسبية %"), height=320, legend=False)))
    res.chart("matrix", L("House of Quality matrix", "مصفوفة بيت الجودة"), lambda lang: F.figure(
        [F.heatmap([[rel.get((q, c), 0) for c in chars] for q in reqs], list(chars), reqs, "rel",
                   text=[[{9: "●", 3: "○", 1: "△"}.get(int(rel.get((q, c), 0)), "") for c in chars] for q in reqs], zmin=0, zmax=9)],
        F.layout(None, None, height=max(280, 46 * len(reqs) + 140), legend=False, x_type="category", y_type="category")))
    res.insight("critical", f"Focus engineering effort on \"{ranked[0]}\" ({tech[ranked[0]] / tot * 100:.0f}% of technical importance).",
                f"ركّز الجهد الهندسي على \"{ranked[0]}\" ({tech[ranked[0]] / tot * 100:.0f}% من الأهمية الفنية).", key="top")
    unaddressed = [q for q in reqs if max((rel.get((q, c), 0) for c in chars), default=0) < 9]
    if unaddressed:
        res.insight("warning", f"No strong technical link for: {join_names(unaddressed[:5], 'en')}. These customer needs may not be delivered.",
                    f"لا توجد علاقة فنية قوية مع: {join_names(unaddressed[:5], 'ar')}. قد لا تتحقق احتياجات العميل هذه.", key="unaddressed")
    unused = [c for c in chars if tech[c] == 0]
    if unused:
        res.insight("info", f"Characteristics that serve no stated requirement: {join_names(unused, 'en')}.", f"خصائص لا تخدم أي متطلب مذكور: {join_names(unused, 'ar')}.", key="unused")
    return res


QFD_SPEC = ToolSpec("qfd", [
    Field("requirement", L("Customer requirement", "متطلب العميل"), "string", aliases=["whats", "what", "need", "voice of customer", "المتطلب", "الحاجة"]),
    Field("importance", L("Importance (1–5)", "الأهمية (1–5)"), "number", min=0, max=10, aliases=["weight", "priority", "الوزن", "الأولوية"]),
    Field("characteristic", L("Technical characteristic", "الخاصية الفنية"), "string", aliases=["hows", "how", "technical", "spec", "الخاصية", "المواصفة"]),
    Field("relationship", L("Relationship (9 / 3 / 1 / 0)", "العلاقة (9 / 3 / 1 / 0)"), "select", options=REL, aliases=["strength", "rel", "القوة"]),
], run_qfd, min_rows=2, example_rows=[
    {"requirement": q, "importance": imp, "characteristic": c, "relationship": rv}
    for q, imp, rels in [("Door closes easily", 5, ["9", "3", "0", "1"]), ("No water leak", 4, ["1", "9", "3", "0"]),
                         ("No wind noise", 3, ["0", "9", "1", "0"]), ("Stays open on a slope", 2, ["3", "0", "0", "9"])]
    for c, rv in zip(["Closing effort (N)", "Seal compression (mm)", "Gap uniformity (mm)", "Check-link force (N)"], rels)])


def run_matrix(rows, params, ctx) -> Result:
    ritems: OrderedDict[str, None] = OrderedDict()
    citems: OrderedDict[str, None] = OrderedDict()
    val: dict[tuple[str, str], float] = {}
    for r in rows:
        ritems.setdefault(r["row_item"].strip(), None)
        citems.setdefault(r["column_item"].strip(), None)
        val[(r["row_item"].strip(), r["column_item"].strip())] = r["strength"]
    if not any(v for v in val.values()):
        fail("all_zero", "All relationship strengths are zero.", "جميع قيم قوة العلاقات تساوي صفرًا.", column="strength")
    rt = {a: sum(val.get((a, b), 0) for b in citems) for a in ritems}
    ct = {b: sum(val.get((a, b), 0) for a in ritems) for b in citems}
    R, C = list(ritems), list(citems)
    res = Result()
    res.metric("row_items", L("Row items", "عناصر الصفوف"), len(R))
    res.metric("column_items", L("Column items", "عناصر الأعمدة"), len(C))
    res.metric("links", L("Non-zero relationships", "العلاقات غير الصفرية"), sum(1 for v in val.values() if v))
    top_r, top_c = max(R, key=rt.get), max(C, key=ct.get)
    res.metric("strongest_row", L("Most connected row item", "أكثر عنصر صفوف ارتباطًا"), top_r, display=top_r)
    res.metric("strongest_column", L("Most connected column item", "أكثر عنصر أعمدة ارتباطًا"), top_c, display=top_c)
    res.table("matrix", L("Matrix", "المصفوفة"), [("item", L("Item", "العنصر"))] + [(f"c{i}", L(c, c)) for i, c in enumerate(C)] + [("total", L("Total", "الإجمالي"))],
              [{"item": a, **{f"c{i}": val.get((a, b)) for i, b in enumerate(C)}, "total": rt[a]} for a in R] +
              [{"item": L("Total", "الإجمالي"), **{f"c{i}": ct[b] for i, b in enumerate(C)}, "total": sum(rt.values())}])
    res.chart("matrix", L("Matrix diagram", "مخطط المصفوفة"), lambda lang: F.figure(
        [F.heatmap([[val.get((a, b), 0) for b in C] for a in R], C, R, "strength", text=[[fmt(val[(a, b)]) if val.get((a, b)) else "" for b in C] for a in R])],
        F.layout(None, None, height=max(280, 46 * len(R) + 140), legend=False, x_type="category", y_type="category")))
    res.insight("info", f"Strongest links: row \"{top_r}\" (total {fmt(rt[top_r])}) and column \"{top_c}\" (total {fmt(ct[top_c])}).",
                f"أقوى الارتباطات: الصف \"{top_r}\" (الإجمالي {fmt(rt[top_r])}) والعمود \"{top_c}\" (الإجمالي {fmt(ct[top_c])}).", key="top")
    empty_r = [a for a in R if rt[a] == 0]
    empty_c = [b for b in C if ct[b] == 0]
    if empty_r or empty_c:
        res.insight("warning", f"Items with no relationship: {join_names(empty_r + empty_c, 'en')}.", f"عناصر بلا أي علاقة: {join_names(empty_r + empty_c, 'ar')}.", key="empty")
    return res


MATRIX_SPEC = ToolSpec("matrix", [
    Field("row_item", L("Row item", "عنصر الصف"), "string", aliases=["row", "item a", "العنصر أ", "الصف"]),
    Field("column_item", L("Column item", "عنصر العمود"), "string", aliases=["column", "item b", "العنصر ب", "العمود"]),
    Field("strength", L("Strength", "القوة"), "number", min=0, aliases=["relationship", "value", "score", "العلاقة", "القيمة"]),
], run_matrix, min_rows=2, example_rows=[
    {"row_item": a, "column_item": b, "strength": s}
    for a, vals in [("Late delivery", [9, 3, 0]), ("Wrong quantity", [1, 9, 3]), ("Damaged packaging", [0, 3, 9])]
    for b, s in zip(["Planning", "Warehouse", "Transport"], vals)])


# --------------------------------------------------------------------------- interrelationship digraph & tree

def run_digraph(rows, params, ctx) -> Result:
    pairs = []
    factors: OrderedDict[str, str] = OrderedDict()
    seen = set()
    for r in rows:
        a, b = r["cause"].strip(), r["effect"].strip()
        if a.casefold() == b.casefold():
            raise ValidationFailed([err("self_link", "A factor cannot cause itself.", "لا يمكن أن يكون العامل سببًا لنفسه.", row=r["_row"], column="effect")])
        factors.setdefault(a.casefold(), a)
        factors.setdefault(b.casefold(), b)
        k = (a.casefold(), b.casefold())
        if k not in seen:
            seen.add(k)
            pairs.append(k)
    out_d = defaultdict(int)
    in_d = defaultdict(int)
    for a, b in pairs:
        out_d[a] += 1
        in_d[b] += 1
    keys = list(factors)
    driver = max(keys, key=lambda k: (out_d[k] - in_d[k], out_d[k]))
    outcome = max(keys, key=lambda k: (in_d[k] - out_d[k], in_d[k]))
    res = Result()
    res.metric("factors", L("Factors", "العوامل"), len(keys))
    res.metric("links", L("Cause → effect links", "روابط السبب ← الأثر"), len(pairs))
    res.metric("key_driver", L("Key driver (most outgoing)", "المحرك الرئيسي (الأكثر تأثيرًا)"), factors[driver], display=factors[driver])
    res.metric("key_outcome", L("Key outcome (most incoming)", "النتيجة الرئيسية (الأكثر تأثرًا)"), factors[outcome], display=factors[outcome])
    order = sorted(keys, key=lambda k: -(out_d[k] - in_d[k]))
    res.table("factors", L("Factor influence", "تأثير العوامل"), [
        ("factor", L("Factor", "العامل")), ("out", L("Arrows out (causes)", "الأسهم الخارجة (يسبب)")), ("in", L("Arrows in (is caused by)", "الأسهم الداخلة (يتأثر)")),
        ("role", L("Role", "الدور")),
    ], [{"factor": factors[k], "out": out_d[k], "in": in_d[k],
         "role": L("Driver", "محرك") if out_d[k] > in_d[k] else L("Outcome", "نتيجة") if in_d[k] > out_d[k] else L("Link", "وسيط")} for k in order])

    def network(lang):
        n = len(keys)
        pos = {k: (math.cos(2 * math.pi * i / n - math.pi / 2) * 4, math.sin(2 * math.pi * i / n - math.pi / 2) * 4) for i, k in enumerate(keys)}
        anns = []
        for a, b in pairs:
            (x0, y0), (x1, y1) = pos[a], pos[b]
            anns.append(F.arrow_annotation(x0 + (x1 - x0) * 0.12, y0 + (y1 - y0) * 0.12, x1 - (x1 - x0) * 0.16, y1 - (y1 - y0) * 0.16))
        for k in keys:
            x, y = pos[k]
            hot = k == driver
            anns.append(F.node_annotation(x, y, f"{F.short(factors[k], 20)}<br>{F.tr(lang, 'out', 'خارج')} {out_d[k]} / {F.tr(lang, 'in', 'داخل')} {in_d[k]}",
                                          border=F.DANGER if hot else F.ACCENT, bg="#FDF1EF" if hot else "#FFFFFF"))
        lay = F.blank_layout(height=480, x_range=[-5.6, 5.6], y_range=[-5, 5])
        lay["annotations"] = anns
        return F.figure([{"type": "scatter", "mode": "markers", "x": [p[0] for p in pos.values()], "y": [p[1] for p in pos.values()],
                          "marker": {"size": 1, "color": "#FFFFFF"}, "hoverinfo": "skip", "name": ""}], lay)

    res.chart("digraph", L("Interrelationship digraph", "مخطط العلاقات المتبادلة"), network)
    res.chart("influence", L("Arrows out vs. in", "الأسهم الخارجة مقابل الداخلة"), lambda lang: F.figure(
        [F.bar([factors[k] for k in order], [out_d[k] for k in order], F.tr(lang, "Out", "خارجة"), F.ACCENT),
         F.bar([factors[k] for k in order], [in_d[k] for k in order], F.tr(lang, "In", "داخلة"), F.NEUTRAL)],
        F.layout(None, F.tr(lang, "Arrows", "الأسهم"), height=320, barmode="group")))
    res.insight("critical", f"\"{factors[driver]}\" is the key driver ({out_d[driver]} out, {in_d[driver]} in) — address it first.",
                f"\"{factors[driver]}\" هو المحرك الرئيسي ({out_d[driver]} خارجة، {in_d[driver]} داخلة)؛ عالجه أولًا.", key="driver")
    res.insight("info", f"\"{factors[outcome]}\" is mainly an outcome — measure it to track progress.", f"\"{factors[outcome]}\" نتيجة في الغالب؛ قِسها لمتابعة التقدم.", key="outcome")
    mutual = [(a, b) for a, b in pairs if (b, a) in seen and a < b]
    if mutual:
        res.insight("warning", f"Two-way links found ({', '.join(factors[a] + ' ↔ ' + factors[b] for a, b in mutual[:3])}); decide which direction dominates.",
                    f"وُجدت روابط في الاتجاهين ({'، '.join(factors[a] + ' ↔ ' + factors[b] for a, b in mutual[:3])})؛ حدّد الاتجاه الغالب.", key="mutual")
    return res


DIGRAPH_SPEC = ToolSpec("interrelationship", [
    Field("cause", L("Factor (cause)", "العامل (السبب)"), "string", aliases=["from", "source", "driver", "من", "المصدر"]),
    Field("effect", L("Influences (effect)", "يؤثر في (الأثر)"), "string", aliases=["to", "target", "influences", "إلى", "الهدف"]),
], run_digraph, min_rows=2, example_rows=[
    {"cause": "Unclear work standards", "effect": "Operator variation"}, {"cause": "Unclear work standards", "effect": "Long training time"},
    {"cause": "High staff turnover", "effect": "Long training time"}, {"cause": "Long training time", "effect": "Operator variation"},
    {"cause": "Operator variation", "effect": "High scrap"}, {"cause": "Old equipment", "effect": "High scrap"},
    {"cause": "High scrap", "effect": "Late deliveries"}, {"cause": "Unclear work standards", "effect": "High scrap"},
])


def run_tree(rows, params, ctx) -> Result:
    nodes: OrderedDict[str, dict] = OrderedDict()
    for r in rows:
        nid = r["node"].strip()
        if nid.casefold() in {k.casefold() for k in nodes}:
            raise ValidationFailed([err("duplicate_node", f"\"{nid}\" appears twice.", f"العنصر \"{nid}\" مكرر.", row=r["_row"], column="node")])
        nodes[nid] = r
    lookup = {k.casefold(): k for k in nodes}
    errors = []
    parent_of = {}
    for nid, r in nodes.items():
        p = (r.get("parent") or "").strip()
        if p:
            if p.casefold() not in lookup:
                errors.append(err("unknown_parent", f"Parent \"{p}\" is not in the list.", f"العنصر الأب \"{p}\" غير موجود في القائمة.", row=r["_row"], column="parent"))
            else:
                parent_of[nid] = lookup[p.casefold()]
    roots = [n for n in nodes if n not in parent_of]
    if len(roots) != 1:
        errors.append(err("root", f"There must be exactly one top goal (a row with no parent); found {len(roots)}.", f"يجب أن يوجد هدف علوي واحد (صف بلا أب)؛ الموجود {len(roots)}."))
    if errors:
        raise ValidationFailed(errors)
    depth = {}
    for n in nodes:
        d, cur, seen = 0, n, set()
        while cur in parent_of:
            if cur in seen:
                fail("cycle", f"The tree has a loop at \"{cur}\".", f"الشجرة تحتوي على حلقة عند \"{cur}\".")
            seen.add(cur)
            cur = parent_of[cur]
            d += 1
        depth[n] = d
    children = defaultdict(list)
    for n, p in parent_of.items():
        children[p].append(n)
    leaves = [n for n in nodes if not children[n]]
    res = Result()
    res.metric("nodes", L("Items", "العناصر"), len(nodes))
    res.metric("levels", L("Levels", "المستويات"), max(depth.values()) + 1)
    res.metric("leaves", L("Actionable items (leaves)", "البنود القابلة للتنفيذ (الأوراق)"), len(leaves))
    per_level = defaultdict(int)
    for n, d in depth.items():
        per_level[d] += 1
    res.table("nodes", L("Tree items", "عناصر الشجرة"), [
        ("node", L("Item", "العنصر")), ("parent", L("Parent", "الأب")), ("level", L("Level", "المستوى")), ("children", L("Branches", "الفروع")), ("owner", L("Owner", "المسؤول")),
    ], [{"node": n, "parent": parent_of.get(n, ""), "level": depth[n] + 1, "children": len(children[n]), "owner": nodes[n].get("owner") or ""} for n in nodes])
    res.chart("tree", L("Tree diagram", "المخطط الشجري"), lambda lang: F.tree_figure([(n, n, parent_of.get(n)) for n in nodes]))
    res.insight("info", f"{len(leaves)} actionable items across {max(depth.values()) + 1} levels.", f"{len(leaves)} بندًا قابلًا للتنفيذ عبر {max(depth.values()) + 1} مستويات.", key="summary")
    thin = [n for n in nodes if len(children[n]) == 1]
    if thin:
        res.insight("warning", f"Branches with only one sub-item ({join_names(thin[:4], 'en')}) — check whether something is missing.",
                    f"فروع ليس لها إلا عنصر فرعي واحد ({join_names(thin[:4], 'ar')})؛ تحقّق مما إذا كان هناك نقص.", key="thin")
    unowned = [n for n in leaves if not (nodes[n].get("owner") or "").strip()]
    if unowned and len(unowned) < len(leaves):
        res.insight("warning", f"{len(unowned)} actionable item(s) have no owner.", f"{len(unowned)} بندًا قابلًا للتنفيذ بلا مسؤول.", key="owners")
    return res


TREE_SPEC = ToolSpec("tree", [
    Field("node", L("Item", "العنصر"), "string", aliases=["goal", "objective", "means", "task", "الهدف", "الوسيلة", "المهمة"]),
    Field("parent", L("Parent item", "العنصر الأب"), "string", required=False, aliases=["under", "belongs to", "يتبع", "الأب"]),
    Field("owner", L("Owner", "المسؤول"), "string", required=False, aliases=["responsible", "المالك"]),
], run_tree, min_rows=2, example_rows=[
    {"node": "Cut warranty claims by 30%", "parent": ""}, {"node": "Improve design robustness", "parent": "Cut warranty claims by 30%"},
    {"node": "Improve process control", "parent": "Cut warranty claims by 30%"}, {"node": "Faster field feedback", "parent": "Cut warranty claims by 30%"},
    {"node": "DFMEA on top 5 failures", "parent": "Improve design robustness", "owner": "R&D"}, {"node": "Accelerated life test", "parent": "Improve design robustness", "owner": "Lab"},
    {"node": "SPC on critical dimensions", "parent": "Improve process control", "owner": "Quality"}, {"node": "Error-proof assembly", "parent": "Improve process control", "owner": ""},
    {"node": "Weekly claim review", "parent": "Faster field feedback", "owner": "Service"},
])


# --------------------------------------------------------------------------- benchmarking

def run_benchmarking(rows, params, ctx) -> Result:
    tol = float(params.get("par_band_pct") or 2)
    out = []
    for r in rows:
        ours, bench = r["our_value"], r["benchmark_value"]
        if bench == 0:
            raise ValidationFailed([err("zero_benchmark", "The benchmark value cannot be zero (the gap % is undefined).", "لا يمكن أن تكون القيمة المرجعية صفرًا (نسبة الفجوة غير معرّفة).", row=r["_row"], column="benchmark_value")])
        higher = (r.get("direction") or "higher") == "higher"
        gap = (ours - bench) / abs(bench) * 100 * (1 if higher else -1)
        status = "ahead" if gap > tol else "behind" if gap < -tol else "par"
        out.append({"metric": r["metric"], "ours": ours, "bench": bench, "unit": r.get("unit") or "", "direction": "higher" if higher else "lower", "gap": gap, "status": status})
    ST = {"ahead": L("Ahead", "متقدم"), "par": L("At par", "مكافئ"), "behind": L("Behind", "متأخر")}
    behind = sorted([o for o in out if o["status"] == "behind"], key=lambda o: o["gap"])
    res = Result()
    res.metric("metrics", L("Metrics compared", "المؤشرات المقارنة"), len(out))
    res.metric("ahead", ST["ahead"], sum(o["status"] == "ahead" for o in out))
    res.metric("par", ST["par"], sum(o["status"] == "par" for o in out))
    res.metric("behind", ST["behind"], len(behind))
    res.table("gaps", L("Performance gaps", "فجوات الأداء"), [
        ("metric", L("Metric", "المؤشر")), ("ours", L("Ours", "أداؤنا")), ("bench", L("Benchmark", "المرجع")), ("unit", L("Unit", "الوحدة")),
        ("direction", L("Better when", "الأفضل عندما")), ("gap", L("Gap % (+ = better)", "الفجوة % (+ = أفضل)")), ("status", L("Status", "الحالة")),
    ], [{**o, "gap": round(o["gap"], 2), "direction": L("Higher", "أعلى") if o["direction"] == "higher" else L("Lower", "أقل"), "status": ST[o["status"]]} for o in out])
    order = sorted(out, key=lambda o: o["gap"])
    res.chart("gaps", L("Gap to benchmark (positive = better)", "الفجوة عن المرجع (الموجب = أفضل)"), lambda lang: F.figure(
        [F.bar([round(o["gap"], 2) for o in order], [o["metric"] for o in order], "%", [F.DANGER if o["status"] == "behind" else F.ACCENT if o["status"] == "ahead" else F.NEUTRAL for o in order], orientation="h")],
        F.layout(F.tr(lang, "Gap %", "الفجوة %"), None, height=max(260, 46 * len(order) + 100), legend=False)))
    if behind:
        w = behind[0]
        res.insight("critical", f"Largest gap: {w['metric']} is {abs(w['gap']):.1f}% behind the benchmark ({fmt(w['ours'])} vs {fmt(w['bench'])} {w['unit']}).",
                    f"أكبر فجوة: {w['metric']} متأخر بنسبة {abs(w['gap']):.1f}% عن المرجع ({fmt(w['ours'])} مقابل {fmt(w['bench'])} {w['unit']}).", key="gap")
    else:
        res.insight("positive", "No metric is behind the benchmark.", "لا يوجد مؤشر متأخر عن المرجع.", key="none_behind")
    ahead = [o for o in out if o["status"] == "ahead"]
    if ahead:
        res.insight("info", f"Strengths to protect: {join_names([o['metric'] for o in ahead], 'en')}.", f"نقاط قوة يجب الحفاظ عليها: {join_names([o['metric'] for o in ahead], 'ar')}.", key="ahead")
    res.insight("info", "Study how the benchmark achieves its result (practices), not only the number.", "ادرس كيف يحقق المرجع نتيجته (الممارسات)، وليس الرقم فقط.", key="practice")
    return res


BENCHMARK_SPEC = ToolSpec("benchmarking", [
    Field("metric", L("Metric", "المؤشر"), "string", aliases=["kpi", "measure", "indicator", "المقياس"]),
    Field("our_value", L("Our value", "قيمتنا"), "number", aliases=["ours", "current", "us", "الحالي", "أداؤنا"]),
    Field("benchmark_value", L("Benchmark value", "القيمة المرجعية"), "number", aliases=["benchmark", "best", "competitor", "target", "المرجع", "المنافس", "الأفضل"]),
    Field("direction", L("Better when", "الأفضل عندما"), "select", required=False, default="higher", options=[
        opt("higher", "Higher is better", "الأعلى أفضل", "high", "up", "أعلى"), opt("lower", "Lower is better", "الأقل أفضل", "low", "down", "أقل")]),
    Field("unit", L("Unit", "الوحدة"), "string", required=False),
], run_benchmarking, params=[Field("par_band_pct", L("“At par” band ±%", "نطاق التكافؤ ±%"), "number", required=False, min=0, max=20, default=2)],
    min_rows=1, example_params={"par_band_pct": 2}, example_rows=[
        {"metric": "First-pass yield", "our_value": 92.5, "benchmark_value": 98.1, "direction": "higher", "unit": "%"},
        {"metric": "Customer PPM", "our_value": 180, "benchmark_value": 45, "direction": "lower", "unit": "ppm"},
        {"metric": "OEE", "our_value": 71, "benchmark_value": 82, "direction": "higher", "unit": "%"},
        {"metric": "On-time delivery", "our_value": 97.8, "benchmark_value": 97.0, "direction": "higher", "unit": "%"},
        {"metric": "Changeover time", "our_value": 22, "benchmark_value": 9, "direction": "lower", "unit": "min"},
    ])


# --------------------------------------------------------------------------- VOC survey

def run_voc(rows, params, ctx) -> Result:
    scale = int(params.get("scale") or 5)
    qs: OrderedDict[str, list[int]] = OrderedDict()
    for r in rows:
        v = r["response"]
        if not float(v).is_integer() or v < 1 or v > scale:
            raise ValidationFailed([err("out_of_scale", f"Responses must be whole numbers from 1 to {scale} (got {fmt(v)}).",
                                        f"يجب أن تكون الإجابات أعدادًا صحيحة من 1 إلى {scale} (القيمة {fmt(v)}).", row=r["_row"], column="response")])
        qs.setdefault(r["question"].strip(), []).append(int(v))
    out = []
    for q, vals in qs.items():
        n = len(vals)
        top = sum(v >= scale - 1 for v in vals) / n * 100
        bottom = sum(v <= 2 for v in vals) / n * 100
        mean = sum(vals) / n
        sd = math.sqrt(sum((v - mean) ** 2 for v in vals) / (n - 1)) if n > 1 else 0
        out.append({"question": q, "n": n, "mean": mean, "sd": sd, "top": top, "bottom": bottom, "net": top - bottom, "dist": [vals.count(k) / n * 100 for k in range(1, scale + 1)]})
    respondents = len({r.get("respondent") for r in rows if r.get("respondent")}) or max(o["n"] for o in out)
    overall = sum(o["mean"] * o["n"] for o in out) / sum(o["n"] for o in out)
    res = Result()
    res.metric("questions", L("Questions", "الأسئلة"), len(out))
    res.metric("respondents", L("Respondents", "المستجيبون"), respondents)
    res.metric("overall_mean", L(f"Overall mean (1–{scale})", f"المتوسط العام (1–{scale})"), overall, digits=2)
    res.metric("overall_top_box", L("Overall top-2-box", "نسبة الرضا العالي الإجمالية"), sum(o["top"] * o["n"] for o in out) / sum(o["n"] for o in out), "%", 1,
               display=pct(sum(o["top"] * o["n"] for o in out) / sum(o["n"] for o in out)))
    order = sorted(out, key=lambda o: o["net"])
    res.table("questions", L("Results by question", "النتائج حسب السؤال"), [
        ("question", L("Question", "السؤال")), ("n", L("Responses", "الإجابات")), ("mean", L("Mean", "المتوسط")), ("sd", L("Std. dev.", "الانحراف المعياري")),
        ("top", L("Top-2-box %", "أعلى درجتين %")), ("bottom", L("Bottom-2-box %", "أدنى درجتين %")), ("net", L("Net score", "الصافي")),
    ], [{"question": o["question"], "n": o["n"], "mean": round(o["mean"], 2), "sd": round(o["sd"], 2), "top": round(o["top"], 1), "bottom": round(o["bottom"], 1),
         "net": round(o["net"], 1)} for o in sorted(out, key=lambda o: -o["net"])])

    def dist(lang):
        colors = ["#B42318", "#E8857A", "#C9D1CC", "#8DBB9C", "#1F6B45"] if scale == 5 else [F.HEAT[0][1]] * scale
        if scale != 5:
            colors = [f"rgba(31,107,69,{0.15 + 0.85 * k / (scale - 1):.2f})" for k in range(scale)]
        data = [F.bar([round(o["dist"][k], 1) for o in order], [F.short(o["question"], 34) for o in order], str(k + 1), colors[k], orientation="h") for k in range(scale)]
        return F.figure(data, F.layout(F.tr(lang, "Share of responses %", "نسبة الإجابات %"), None, height=max(280, 44 * len(order) + 120), barmode="stack"))

    res.chart("distribution", L("Response distribution", "توزيع الإجابات"), dist)
    worst, best = order[0], order[-1]
    res.insight("critical" if worst["bottom"] >= 30 else "warning", f"Weakest: \"{worst['question']}\" — {worst['bottom']:.0f}% unfavourable, mean {worst['mean']:.2f}.",
                f"الأضعف: \"{worst['question']}\" — {worst['bottom']:.0f}% غير راضين، والمتوسط {worst['mean']:.2f}.", key="worst")
    res.insight("positive", f"Strongest: \"{best['question']}\" — {best['top']:.0f}% favourable.", f"الأقوى: \"{best['question']}\" — {best['top']:.0f}% راضون.", key="best")
    small = [o for o in out if o["n"] < 30]
    if small:
        res.insight("info", f"{len(small)} question(s) have fewer than 30 responses; differences of a few points may be noise.",
                    f"{len(small)} سؤال لديه أقل من 30 إجابة؛ قد تكون الفروق البسيطة مجرد تذبذب عشوائي.", key="sample")
    return res


VOC_SPEC = ToolSpec("voc-surveys", [
    Field("question", L("Question / attribute", "السؤال / الخاصية"), "string", aliases=["item", "attribute", "statement", "البند", "العبارة"]),
    Field("response", L("Rating", "التقييم"), "number", aliases=["score", "answer", "rating", "الدرجة", "الإجابة"]),
    Field("respondent", L("Respondent ID (optional)", "رقم المستجيب (اختياري)"), "string", required=False, aliases=["customer", "id", "العميل"]),
], run_voc, params=[Field("scale", L("Rating scale", "مقياس التقييم"), "select", required=False, default="5", options=[
    opt("5", "1–5", "1–5"), opt("7", "1–7", "1–7"), opt("10", "1–10", "1–10")])], min_rows=2, example_params={"scale": "5"},
    example_rows=[{"question": q, "respondent": f"C{i + 1}", "response": v} for q, vals in [
        ("Product quality", [5, 4, 4, 5, 3, 4, 5, 4, 4, 5]), ("Delivery on time", [3, 2, 4, 2, 3, 1, 2, 3, 4, 2]),
        ("Ease of ordering", [4, 4, 5, 3, 4, 4, 5, 4, 3, 4]), ("Problem resolution", [2, 3, 3, 2, 4, 2, 1, 3, 2, 3])] for i, v in enumerate(vals)])


# --------------------------------------------------------------------------- Kano

KANO_ANS = [opt("like", "I like it", "يعجبني", "1", "like", "delighted", "أحبه", "يسعدني"),
            opt("must", "I expect it", "أتوقعه", "2", "must-be", "must be", "expect", "متوقع", "يجب أن يكون"),
            opt("neutral", "I am neutral", "محايد", "3", "neutral", "don't care", "لا يهم"),
            opt("live", "I can live with it", "أتقبله", "4", "live with", "tolerate", "يمكنني التعايش", "أتحمله"),
            opt("dislike", "I dislike it", "لا يعجبني", "5", "dislike", "أكرهه", "يزعجني")]
_IDX = {"like": 0, "must": 1, "neutral": 2, "live": 3, "dislike": 4}
# rows = functional answer, columns = dysfunctional answer
KANO_TABLE = [["Q", "A", "A", "A", "O"], ["R", "I", "I", "I", "M"], ["R", "I", "I", "I", "M"], ["R", "I", "I", "I", "M"], ["R", "R", "R", "R", "Q"]]
KANO_L = {"A": L("Attractive", "جذّاب"), "O": L("Performance", "أدائي"), "M": L("Must-be", "أساسي"), "I": L("Indifferent", "محايد"),
          "R": L("Reverse", "عكسي"), "Q": L("Questionable", "مشكوك فيه")}


def run_kano(rows, params, ctx) -> Result:
    reqs: OrderedDict[str, dict[str, int]] = OrderedDict()
    for r in rows:
        cat = KANO_TABLE[_IDX[r["functional"]]][_IDX[r["dysfunctional"]]]
        reqs.setdefault(r["requirement"].strip(), defaultdict(int))[cat] += 1
    out = []
    for q, c in reqs.items():
        total = sum(c.values())
        core = c["A"] + c["O"] + c["M"] + c["I"]
        dominant = max("MOAIRQ", key=lambda k: (c[k], "MOAIRQ"[::-1].index(k)))
        better = (c["A"] + c["O"]) / core if core else 0.0
        worse = -(c["O"] + c["M"]) / core if core else 0.0
        out.append({"requirement": q, "n": total, **{k: c[k] for k in "AOMIRQ"}, "category": dominant, "better": better, "worse": worse})
    res = Result()
    res.metric("requirements", L("Requirements", "المتطلبات"), len(out))
    res.metric("responses", L("Answer pairs", "أزواج الإجابات"), len(rows))
    for k in "MOA":
        res.metric(f"count_{k}", KANO_L[k], sum(o["category"] == k for o in out))
    res.table("kano", L("Kano classification", "تصنيف كانو"), [
        ("requirement", L("Requirement", "المتطلب")), ("n", L("Responses", "الإجابات")), ("A", L("A", "جذّاب")), ("O", L("O", "أدائي")), ("M", L("M", "أساسي")),
        ("I", L("I", "محايد")), ("R", L("R", "عكسي")), ("Q", L("Q", "مشكوك")), ("category", L("Category", "الفئة")),
        ("better", L("Satisfaction (better)", "معامل الرضا")), ("worse", L("Dissatisfaction (worse)", "معامل عدم الرضا")),
    ], [{**o, "category": KANO_L[o["category"]], "better": round(o["better"], 3), "worse": round(o["worse"], 3)} for o in out])

    def quad(lang):
        lay = F.layout(F.tr(lang, "Dissatisfaction if absent |worse|", "عدم الرضا عند الغياب |worse|"), F.tr(lang, "Satisfaction if present (better)", "الرضا عند الوجود (better)"),
                       height=420, legend=False)
        lay["xaxis"]["range"] = [0, 1.05]
        lay["yaxis"]["range"] = [0, 1.05]
        F.with_lines(lay, F.hline(0.5, F.MUTED, None, dash="dot"), F.vline(0.5, F.MUTED, None, dash="dot"))
        lay["annotations"] += [
            {"x": 0.25, "y": 1.0, "xref": "x", "yref": "y", "text": KANO_L["A"][lang], "showarrow": False, "font": {"color": F.MUTED}},
            {"x": 0.78, "y": 1.0, "xref": "x", "yref": "y", "text": KANO_L["O"][lang], "showarrow": False, "font": {"color": F.MUTED}},
            {"x": 0.78, "y": 0.04, "xref": "x", "yref": "y", "text": KANO_L["M"][lang], "showarrow": False, "font": {"color": F.MUTED}},
            {"x": 0.25, "y": 0.04, "xref": "x", "yref": "y", "text": KANO_L["I"][lang], "showarrow": False, "font": {"color": F.MUTED}}]
        for o in out:
            lay["annotations"].append({"x": abs(o["worse"]), "y": o["better"], "xref": "x", "yref": "y", "text": F.short(o["requirement"], 20), "showarrow": False,
                                       "yshift": 12, "font": {"size": 11}})
        return F.figure([F.markers([abs(o["worse"]) for o in out], [o["better"] for o in out], "requirements", F.ACCENT, 11)], lay)

    res.chart("kano", L("Kano better–worse diagram", "مخطط كانو (الرضا–عدم الرضا)"), quad)
    musts = [o["requirement"] for o in out if o["category"] == "M"]
    attractive = [o["requirement"] for o in out if o["category"] == "A"]
    if musts:
        res.insight("critical", f"Must-be (deliver without fail): {join_names(musts, 'en')}.", f"أساسي (يجب توفيره دون إخفاق): {join_names(musts, 'ar')}.", key="must")
    if attractive:
        res.insight("positive", f"Attractive (differentiators): {join_names(attractive, 'en')}.", f"جذّاب (عوامل تميّز): {join_names(attractive, 'ar')}.", key="attractive")
    q = sum(o["Q"] for o in out)
    if q / max(len(rows), 1) > 0.1:
        res.insight("warning", f"{q} answer pair(s) are contradictory (questionable) — review the questionnaire wording.",
                    f"{q} من أزواج الإجابات متناقضة (مشكوك فيها)؛ راجع صياغة الاستبيان.", key="questionable")
    return res


KANO_SPEC = ToolSpec("kano", [
    Field("requirement", L("Requirement / feature", "المتطلب / الخاصية"), "string", aliases=["feature", "attribute", "الخاصية", "الميزة"]),
    Field("functional", L("If present, how do you feel?", "إذا توفرت، ما شعورك؟"), "select", options=KANO_ANS, aliases=["functional answer", "present", "الإجابة الوظيفية"]),
    Field("dysfunctional", L("If absent, how do you feel?", "إذا غابت، ما شعورك؟"), "select", options=KANO_ANS, aliases=["dysfunctional answer", "absent", "الإجابة غير الوظيفية"]),
], run_kano, min_rows=1, example_rows=[
    {"requirement": q, "functional": f, "dysfunctional": d} for q, pairs in [
        ("Parts arrive undamaged", [("must", "dislike"), ("neutral", "dislike"), ("must", "dislike"), ("like", "dislike"), ("must", "dislike")]),
        ("Online order tracking", [("like", "neutral"), ("like", "live"), ("like", "neutral"), ("like", "dislike"), ("neutral", "neutral")]),
        ("Shorter lead time", [("like", "dislike"), ("like", "dislike"), ("like", "live"), ("must", "dislike"), ("like", "dislike")]),
        ("Branded packaging", [("neutral", "neutral"), ("neutral", "neutral"), ("like", "neutral"), ("neutral", "live"), ("neutral", "neutral")])]
    for f, d in pairs])
