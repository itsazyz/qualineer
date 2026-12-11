"""Structured worksheets. These organise, validate and summarise team input; they do not invent content.

Generic categorised worksheets: affinity (17), SWOT (24), PESTLE (25), Porter five forces (26), SIPOC (27),
turtle (28), brainstorming (36), brainwriting 6-3-5 (37), six thinking hats (38).
Specific worksheets: 5 Whys (32), 8D (35), control plan (43), PDCA (50), SDCA (51).
"""
from __future__ import annotations

from collections import OrderedDict, defaultdict
from datetime import date

from . import figures as F
from .base import Field, L, Result, ToolSpec, ValidationFailed, err, fail, fmt, join_names, opt, pct


def categorised_worksheet(slug: str, *, item: Field, category: Field, score: Field | None, extra: list[Field] | None = None,
                          free_categories: bool = False, expect_all: bool = True, min_rows: int = 1, example_rows: list[dict] | None = None,
                          score_mode: str = "sum", headline: dict | None = None, params: list[Field] | None = None,
                          extra_checks=None) -> ToolSpec:
    options = category.options or []
    labels = {o["value"]: o["label"] for o in options}

    def run(rows, prm, ctx) -> Result:
        groups: OrderedDict[str, list[dict]] = OrderedDict()
        display = {}
        if not free_categories:
            for o in options:
                groups[o["value"]] = []
                display[o["value"]] = o["label"]
        seen, dupes = set(), []
        for r in rows:
            raw_cat = (r.get(category.key) or "").strip()
            if free_categories and not raw_cat:
                key, shown = "general", L("General", "عام")
            else:
                key = r[category.key] if not free_categories else raw_cat.casefold()
                shown = labels.get(key) or L(raw_cat, raw_cat)
            display.setdefault(key, shown)
            k2 = (key, r[item.key].strip().casefold())
            if k2 in seen:
                dupes.append(r[item.key])
                continue
            seen.add(k2)
            groups.setdefault(key, []).append(r)
        total = sum(len(v) for v in groups.values())
        res = Result()
        res.metric("items", L("Items", "البنود"), total)
        filled = [k for k, v in groups.items() if v]
        res.metric("groups_filled", L("Groups with items", "المجموعات المعبأة"), len(filled), display=f"{len(filled)} / {len(groups)}")
        biggest = max(filled, key=lambda k: len(groups[k]))
        res.metric("largest_group", L("Largest group", "أكبر مجموعة"), biggest if not free_categories else display[biggest]["en"], display=display[biggest])
        scored = score is not None and any(r.get(score.key) is not None for v in groups.values() for r in v)
        agg = {}
        if scored:
            for k, v in groups.items():
                vals = [r[score.key] for r in v if r.get(score.key) is not None]
                agg[k] = (sum(vals) / len(vals) if score_mode == "mean" else sum(vals)) if vals else None
        cols = [("group", category.label), ("item", item.label)] + [(f.key, f.label) for f in (extra or [])]
        if score is not None:
            cols.append((score.key, score.label))
        trows = []
        for k, v in groups.items():
            for r in sorted(v, key=lambda r: -(r.get(score.key) or 0) if score else 0):
                row = {"group": display[k], "item": r[item.key]}
                for f in extra or []:
                    val = r.get(f.key)
                    row[f.key] = next((o["label"] for o in f.options or [] if o["value"] == val), val) if f.options else (val if val is not None else "")
                if score is not None:
                    row[score.key] = r.get(score.key)
                trows.append(row)
        res.table("items", L("Worksheet", "ورقة العمل"), cols, trows)
        summary_cols = [("group", category.label), ("count", L("Items", "البنود"))]
        if scored:
            summary_cols.append(("score", L("Average score" if score_mode == "mean" else "Total score", "متوسط الدرجة" if score_mode == "mean" else "مجموع الدرجات")))
        res.table("summary", L("Summary by group", "ملخص المجموعات"), summary_cols,
                  [{"group": display[k], "count": len(v), **({"score": round(agg[k], 3) if agg.get(k) is not None else None} if scored else {})} for k, v in groups.items()])
        keys = list(groups)

        def bars(lang):
            ys = [round(agg[k], 3) if scored and agg.get(k) is not None else (0 if scored else len(groups[k])) for k in keys]
            colors = [F.ACCENT if groups[k] else F.NEUTRAL for k in keys]
            ytitle = (F.tr(lang, "Average score", "متوسط الدرجة") if score_mode == "mean" else F.tr(lang, "Total score", "مجموع الدرجات")) if scored else F.tr(lang, "Items", "البنود")
            return F.figure([F.bar([display[k][lang] for k in keys], ys, ytitle, colors)], F.layout(None, ytitle, height=320, legend=False))

        res.chart("groups", L("Items by group", "البنود حسب المجموعة"), bars)
        empty = [k for k in keys if not groups[k]]
        if expect_all and empty:
            res.insight("warning", f"Nothing listed yet under {join_names([display[k]['en'] for k in empty], 'en')}.",
                        f"لا توجد بنود بعد ضمن {join_names([display[k]['ar'] for k in empty], 'ar')}.", key="empty")
        res.insight("info", f"{display[biggest]['en']} has the most items ({len(groups[biggest])} of {total}).",
                    f"تضم {display[biggest]['ar']} أكبر عدد من البنود ({len(groups[biggest])} من {total}).", key="largest")
        if scored:
            ranked = sorted((r for v in groups.values() for r in v if r.get(score.key) is not None), key=lambda r: -r[score.key])[:3]
            if ranked and score_mode == "sum":
                res.insight("critical", f"Highest-rated: {join_names([r[item.key] for r in ranked], 'en')}.", f"الأعلى تقييمًا: {join_names([r[item.key] for r in ranked], 'ar')}.", key="top")
            if score_mode == "mean":
                hi = max((k for k in keys if agg.get(k) is not None), key=lambda k: agg[k])
                res.insight("critical", f"Strongest {category.label['en'].lower()}: {display[hi]['en']} (average {agg[hi]:.1f}).",
                            f"الأقوى: {display[hi]['ar']} (المتوسط {agg[hi]:.1f}).", key="top_group")
        if headline:
            headline(res, groups, agg, display)
        if dupes:
            res.insight("warning", f"Duplicate items were ignored: {join_names(dupes[:5], 'en')}.", f"تم تجاهل البنود المكررة: {join_names(dupes[:5], 'ar')}.", key="dupes")
        if extra_checks:
            extra_checks(res, rows)
        return res

    return ToolSpec(slug, [item, category] + (extra or []) + ([score] if score else []), run, params=params or [], min_rows=min_rows,
                    engine_kind="worksheet", example_rows=example_rows or [])


ITEM = Field("item", L("Item", "البند"), "string", aliases=["idea", "point", "factor", "text", "description", "الفكرة", "النقطة", "العامل", "الوصف"])
IMPORTANCE = Field("score", L("Importance (1–5)", "الأهمية (1–5)"), "number", required=False, min=0, max=5, aliases=["importance", "weight", "rating", "الأهمية", "الوزن"])
VOTES = Field("score", L("Votes", "الأصوات"), "number", required=False, min=0, aliases=["votes", "dots", "score", "الأصوات", "النقاط"])

SWOT_SPEC = categorised_worksheet("swot", item=ITEM, score=IMPORTANCE, category=Field("quadrant", L("Quadrant", "الربع"), "select", options=[
    opt("strength", "Strengths", "نقاط القوة", "s", "strength", "قوة", "القوة"), opt("weakness", "Weaknesses", "نقاط الضعف", "w", "weakness", "ضعف", "الضعف"),
    opt("opportunity", "Opportunities", "الفرص", "o", "opportunity", "فرصة", "فرص"), opt("threat", "Threats", "التهديدات", "t", "threat", "تهديد", "تهديدات")],
    aliases=["category", "swot", "type", "الفئة", "النوع"]), example_rows=[
    {"item": "Experienced welding team", "quadrant": "Strengths", "score": 4}, {"item": "ISO 9001 and IATF certified", "quadrant": "Strengths", "score": 5},
    {"item": "Ageing paint line", "quadrant": "Weaknesses", "score": 4}, {"item": "No in-house metrology lab", "quadrant": "Weaknesses", "score": 3},
    {"item": "EV battery tray demand", "quadrant": "Opportunities", "score": 5}, {"item": "Local-content incentives", "quadrant": "Opportunities", "score": 3},
    {"item": "Low-cost imports", "quadrant": "Threats", "score": 4}, {"item": "Steel price volatility", "quadrant": "Threats", "score": 3}])

PESTLE_SPEC = categorised_worksheet("pestle", item=ITEM, score=IMPORTANCE, category=Field("factor_type", L("Factor", "العامل"), "select", options=[
    opt("political", "Political", "سياسي", "p", "politics", "سياسية"), opt("economic", "Economic", "اقتصادي", "e", "economy", "اقتصادية"),
    opt("social", "Social", "اجتماعي", "s", "society", "اجتماعية"), opt("technological", "Technological", "تقني", "t", "technology", "تقنية", "تكنولوجي"),
    opt("legal", "Legal", "قانوني", "l", "law", "regulatory", "قانونية", "تشريعي"), opt("environmental", "Environmental", "بيئي", "environment", "بيئية")],
    aliases=["category", "pestle", "type", "الفئة", "النوع"]), example_rows=[
    {"item": "New import tariffs on steel", "factor_type": "Political", "score": 4}, {"item": "Interest rates raise capex cost", "factor_type": "Economic", "score": 3},
    {"item": "Skilled-labour shortage", "factor_type": "Social", "score": 4}, {"item": "Vision systems getting cheaper", "factor_type": "Technological", "score": 3},
    {"item": "Extended producer responsibility law", "factor_type": "Legal", "score": 4}, {"item": "Customer CO₂ reporting demands", "factor_type": "Environmental", "score": 5}])


def _porter_headline(res, groups, agg, display):
    vals = [v for v in agg.values() if v is not None]
    if vals:
        avg = sum(vals) / len(vals)
        res.metric("average_intensity", L("Average force intensity (1–5)", "متوسط شدة القوى (1–5)"), avg, digits=2)
        verdict = ("critical", "low", "منخفضة") if avg >= 3.5 else ("warning", "moderate", "متوسطة") if avg >= 2.5 else ("positive", "high", "مرتفعة")
        res.insight(verdict[0], f"Average intensity {avg:.1f}/5 — industry attractiveness looks {verdict[1]}.",
                    f"متوسط الشدة {avg:.1f}/5؛ جاذبية القطاع تبدو {verdict[2]}.", key="attractiveness")


PORTER_SPEC = categorised_worksheet("porter-five-forces", item=Field("item", L("Evidence / driver", "الدليل / المحرك"), "string", aliases=ITEM.aliases),
                                    score=Field("score", L("Intensity (1–5)", "الشدة (1–5)"), "number", required=False, min=1, max=5, aliases=["intensity", "strength", "rating", "الشدة", "القوة"]),
                                    score_mode="mean", headline=_porter_headline, category=Field("force", L("Force", "القوة"), "select", options=[
    opt("rivalry", "Competitive rivalry", "حدة المنافسة", "rivalry", "competition", "المنافسة"), opt("new_entrants", "Threat of new entrants", "تهديد الداخلين الجدد", "entrants", "new entrants", "الداخلين"),
    opt("substitutes", "Threat of substitutes", "تهديد البدائل", "substitutes", "substitution", "البدائل"), opt("buyers", "Buyer power", "قوة المشترين", "buyers", "customers", "buyer power", "العملاء", "المشترين"),
    opt("suppliers", "Supplier power", "قوة الموردين", "suppliers", "supplier power", "الموردين")], aliases=["category", "type", "الفئة"]), example_rows=[
    {"item": "Five regional competitors with similar cost", "force": "Competitive rivalry", "score": 4},
    {"item": "High tooling investment needed", "force": "Threat of new entrants", "score": 2},
    {"item": "Composite parts replacing steel", "force": "Threat of substitutes", "score": 3},
    {"item": "Two OEMs buy 70% of output", "force": "Buyer power", "score": 5},
    {"item": "Few certified resin suppliers", "force": "Supplier power", "score": 4}])

SIPOC_SPEC = categorised_worksheet("sipoc", item=ITEM, score=None, category=Field("element", L("SIPOC element", "عنصر SIPOC"), "select", options=[
    opt("suppliers", "Suppliers", "الموردون", "s", "supplier", "مورد", "المورد"), opt("inputs", "Inputs", "المدخلات", "i", "input", "مدخل"),
    opt("process", "Process", "العملية", "p", "steps", "process step", "خطوة", "الخطوات"), opt("outputs", "Outputs", "المخرجات", "o", "output", "مخرج"),
    opt("customers", "Customers", "العملاء", "c", "customer", "عميل", "العميل")], aliases=["column", "category", "type", "الفئة"]), example_rows=[
    {"item": "Steel coil supplier", "element": "Suppliers"}, {"item": "Paint supplier", "element": "Suppliers"}, {"item": "Steel coils", "element": "Inputs"},
    {"item": "Customer drawings", "element": "Inputs"}, {"item": "Blank", "element": "Process"}, {"item": "Stamp", "element": "Process"}, {"item": "Weld", "element": "Process"},
    {"item": "Paint", "element": "Process"}, {"item": "Pack", "element": "Process"}, {"item": "Painted brackets", "element": "Outputs"},
    {"item": "Inspection report", "element": "Outputs"}, {"item": "Assembly plant", "element": "Customers"}])


def _sipoc_checks(res, rows):
    steps = [r for r in rows if r["element"] == "process"]
    if steps and not 4 <= len(steps) <= 7:
        res.insight("info", f"The process has {len(steps)} steps; SIPOC works best at a high level (about 4–7 steps).",
                    f"تحتوي العملية على {len(steps)} خطوات؛ يعمل SIPOC بشكل أفضل على مستوى عام (نحو 4 إلى 7 خطوات).", key="steps")


SIPOC_SPEC = categorised_worksheet("sipoc", item=ITEM, score=None, category=SIPOC_SPEC.columns[1], example_rows=SIPOC_SPEC.example_rows, extra_checks=_sipoc_checks)

TURTLE_SPEC = categorised_worksheet("turtle", item=ITEM, score=None, category=Field("element", L("Turtle element", "عنصر مخطط السلحفاة"), "select", options=[
    opt("process", "Process", "العملية", "process name", "اسم العملية"), opt("inputs", "Inputs", "المدخلات", "input", "مدخل"), opt("outputs", "Outputs", "المخرجات", "output", "مخرج"),
    opt("with_what", "With what (resources)", "بماذا (الموارد)", "resources", "equipment", "materials", "الموارد", "المعدات"),
    opt("with_whom", "With whom (people)", "بمن (الأفراد)", "people", "competence", "who", "الأفراد", "الكفاءات"),
    opt("how", "How (methods)", "كيف (الطرق)", "methods", "procedures", "الطرق", "الإجراءات"),
    opt("measures", "How well (measures)", "ما مدى الجودة (المقاييس)", "kpi", "measures", "kpis", "المقاييس", "المؤشرات")], aliases=["leg", "category", "type", "الفئة"]),
    example_rows=[{"item": "Incoming inspection", "element": "Process"}, {"item": "Supplier delivery + certificate", "element": "Inputs"},
                  {"item": "Accepted lot in stock", "element": "Outputs"}, {"item": "Rejected lot tag", "element": "Outputs"}, {"item": "Calipers, CMM", "element": "With what (resources)"},
                  {"item": "Certified inspector", "element": "With whom (people)"}, {"item": "Sampling plan WI-12", "element": "How (methods)"},
                  {"item": "Inspection lead time", "element": "How well (measures)"}, {"item": "Escaped defects", "element": "How well (measures)"}])

AFFINITY_SPEC = categorised_worksheet("affinity", item=Field("item", L("Idea / observation", "الفكرة / الملاحظة"), "string", aliases=ITEM.aliases),
                                      category=Field("group", L("Theme (group)", "المحور (المجموعة)"), "string", aliases=["theme", "cluster", "header", "المحور", "المجموعة", "العنوان"]),
                                      score=VOTES, free_categories=True, expect_all=False, min_rows=2, example_rows=[
    {"item": "Instructions hard to read", "group": "Work instructions", "score": 3}, {"item": "Pictures missing in WI", "group": "Work instructions", "score": 2},
    {"item": "Torque tool drifts", "group": "Equipment", "score": 4}, {"item": "No spare nozzles", "group": "Equipment", "score": 1},
    {"item": "New hires start without buddy", "group": "Training", "score": 5}, {"item": "No refresher for night shift", "group": "Training", "score": 2},
    {"item": "Parts arrive mixed", "group": "Logistics", "score": 2}])


def _affinity_check(res, rows):
    groups = defaultdict(int)
    for r in rows:
        groups[r["group"].strip().casefold()] += 1
    singles = [g for g, n in groups.items() if n == 1]
    if singles:
        res.insight("info", f"{len(singles)} theme(s) hold a single idea — merge them or confirm they stand alone.",
                    f"{len(singles)} محور يضم فكرة واحدة فقط؛ ادمجها أو أكّد استقلالها.", key="singles")


AFFINITY_SPEC = categorised_worksheet("affinity", item=AFFINITY_SPEC.columns[0], category=AFFINITY_SPEC.columns[1], score=VOTES, free_categories=True,
                                      expect_all=False, min_rows=2, example_rows=AFFINITY_SPEC.example_rows, extra_checks=_affinity_check)

BRAINSTORM_SPEC = categorised_worksheet("brainstorming", item=Field("item", L("Idea", "الفكرة"), "string", aliases=ITEM.aliases),
                                        category=Field("theme", L("Theme (optional)", "المحور (اختياري)"), "string", aliases=["group", "topic", "category", "المحور", "الموضوع"]),
                                        score=VOTES, free_categories=True, expect_all=False, min_rows=2, example_rows=[
    {"item": "Colour-coded bins per part", "theme": "Mix-ups", "score": 6}, {"item": "Barcode check at kitting", "theme": "Mix-ups", "score": 8},
    {"item": "Shadow board for tools", "theme": "Tools", "score": 3}, {"item": "Torque tool auto-calibration reminder", "theme": "Tools", "score": 4},
    {"item": "Daily 10-minute quality talk", "theme": "People", "score": 2}, {"item": "Buddy system for new operators", "theme": "People", "score": 5}])
BRAINSTORM_SPEC.columns[1].required = False


def _brainwriting_checks(res, rows):
    participants = {r.get("participant") for r in rows if r.get("participant")}
    rounds = {r["round"] for r in rows}
    expected = max(len(participants), 1) * 3 * max(len(rounds), 1)
    res.metric("participants", L("Participants", "المشاركون"), len(participants))
    res.insight("info", f"{len(rows)} ideas from {len(participants) or '?'} participant(s) over {len(rounds)} round(s); the 6-3-5 method targets up to 108 ideas.",
                f"{len(rows)} فكرة من {len(participants) or '؟'} مشاركًا خلال {len(rounds)} جولات؛ تستهدف طريقة 6-3-5 حتى 108 أفكار.", key="volume")
    if len(rows) < expected * 0.6:
        res.insight("warning", "Fewer ideas than expected for the rounds run — encourage three ideas per person per round.",
                    "عدد الأفكار أقل من المتوقع للجولات المنفذة؛ شجّع كل شخص على ثلاث أفكار في كل جولة.", key="low")


BRAINWRITING_SPEC = categorised_worksheet("brainwriting-635", item=Field("item", L("Idea", "الفكرة"), "string", aliases=ITEM.aliases),
                                          category=Field("round", L("Round (1–6)", "الجولة (1–6)"), "select", options=[opt(str(i), f"Round {i}", f"الجولة {i}", f"r{i}", f"round {i}") for i in range(1, 7)],
                                                         aliases=["round", "r", "الجولة"]),
                                          extra=[Field("participant", L("Participant", "المشارك"), "string", required=False, aliases=["person", "name", "author", "الاسم", "الكاتب"])],
                                          score=VOTES, expect_all=False, min_rows=2, extra_checks=_brainwriting_checks, example_rows=[
    {"item": i, "round": str(r), "participant": p} for r, p, i in [
        (1, "P1", "Pre-heat moulds before shift"), (1, "P1", "Check resin moisture"), (1, "P1", "Clean vents weekly"), (1, "P2", "Add cavity pressure sensor"),
        (1, "P2", "Slow injection near end of fill"), (1, "P2", "Train setters on recipes"), (2, "P1", "Dryer alarm for dew point"), (2, "P1", "Lock recipe parameters"),
        (2, "P1", "Visual standard for flash"), (2, "P2", "Moisture check in incoming inspection"), (2, "P2", "Mould temperature logging"), (2, "P2", "Vent depth gauge")]])

HATS = [opt("white", "White (facts)", "الأبيض (الحقائق)", "facts", "information", "أبيض", "حقائق"), opt("red", "Red (feelings)", "الأحمر (المشاعر)", "feelings", "emotion", "أحمر", "مشاعر"),
        opt("black", "Black (risks)", "الأسود (المخاطر)", "risks", "caution", "أسود", "مخاطر"), opt("yellow", "Yellow (benefits)", "الأصفر (الفوائد)", "benefits", "optimism", "أصفر", "فوائد"),
        opt("green", "Green (ideas)", "الأخضر (الأفكار)", "ideas", "creativity", "أخضر", "أفكار"), opt("blue", "Blue (process)", "الأزرق (إدارة التفكير)", "process", "control", "أزرق")]
SIX_HATS_SPEC = categorised_worksheet("six-thinking-hats", item=Field("item", L("Contribution", "المساهمة"), "string", aliases=ITEM.aliases),
                                      category=Field("hat", L("Hat", "القبعة"), "select", options=HATS, aliases=["colour", "color", "perspective", "اللون", "المنظور"]),
                                      score=None, example_rows=[
    {"item": "Scrap rate is 4.2% vs 2% target", "hat": "White (facts)"}, {"item": "Operators feel blamed for scrap", "hat": "Red (feelings)"},
    {"item": "New mould costs 6 weeks of downtime", "hat": "Black (risks)"}, {"item": "Lower scrap frees one shift a week", "hat": "Yellow (benefits)"},
    {"item": "Trial a vent modification first", "hat": "Green (ideas)"}, {"item": "Decide next Monday after trial data", "hat": "Blue (process)"}])


def _hats_check(res, rows):
    hats = defaultdict(int)
    for r in rows:
        hats[r["hat"]] += 1
    total = len(rows)
    if hats.get("black", 0) > total * 0.4:
        res.insight("warning", "The discussion is dominated by the black hat (risks); make room for green and yellow thinking.",
                    "يغلب على النقاش القبعة السوداء (المخاطر)؛ أفسح المجال للتفكير الأخضر والأصفر.", key="black")


SIX_HATS_SPEC = categorised_worksheet("six-thinking-hats", item=SIX_HATS_SPEC.columns[0], category=SIX_HATS_SPEC.columns[1], score=None,
                                      example_rows=SIX_HATS_SPEC.example_rows, extra_checks=_hats_check)


# --------------------------------------------------------------------------- 5 Whys

def run_five_whys(rows, params, ctx) -> Result:
    problem = (params.get("problem") or "").strip()
    if not problem:
        fail("missing_problem", "State the problem you are asking “why” about.", "اكتب المشكلة التي تسأل عنها «لماذا».", column="problem")
    chain = rows
    unverified = [i + 1 for i, r in enumerate(chain) if (r.get("verified") or "no") != "yes"]
    root = chain[-1]["answer"]
    res = Result()
    res.metric("depth", L("Why levels", "مستويات لماذا"), len(chain))
    res.metric("verified", L("Answers verified with evidence", "إجابات مؤكدة بالدليل"), len(chain) - len(unverified), display=f"{len(chain) - len(unverified)} / {len(chain)}")
    res.metric("root_cause", L("Root cause (last why)", "السبب الجذري (آخر لماذا)"), root, display=root)
    res.table("chain", L("Why chain", "سلسلة لماذا"), [
        ("level", L("Why #", "رقم لماذا")), ("question", L("Why?", "لماذا؟")), ("answer", L("Because…", "لأن…")), ("evidence", L("Evidence", "الدليل")), ("verified", L("Verified", "مؤكد")),
    ], [{"level": i + 1, "question": problem if i == 0 else chain[i - 1]["answer"], "answer": r["answer"], "evidence": r.get("evidence") or "",
         "verified": L("Yes", "نعم") if (r.get("verified") or "no") == "yes" else L("No", "لا")} for i, r in enumerate(chain)])

    def ladder(lang):
        items = [(problem, F.AMBER)] + [(r["answer"], F.DANGER if i == len(chain) - 1 else F.ACCENT) for i, r in enumerate(chain)]
        anns = []
        for i, (text, color) in enumerate(items):
            y = -i * 1.4
            prefix = F.tr(lang, "Problem", "المشكلة") if i == 0 else F.tr(lang, f"Why {i}", f"لماذا {i}")
            anns.append(F.node_annotation(0, y, f"<b>{prefix}</b>: {F.short(text, 60)}", border=color, bg="#FDF1EF" if color == F.DANGER else "#FFFFFF", size=12))
            if i:
                anns.append(F.arrow_annotation(0, y + 1.4 - 0.45, 0, y + 0.4))
        lay = F.blank_layout(height=max(320, 90 * len(items) + 40), x_range=[-6, 6], y_range=[-(len(items) - 1) * 1.4 - 0.8, 0.8])
        lay["annotations"] = anns
        return F.figure([{"type": "scatter", "mode": "markers", "x": [0], "y": [0], "marker": {"size": 1, "color": "#FFFFFF"}, "hoverinfo": "skip", "name": ""}], lay)

    res.chart("chain", L("5 Whys chain", "سلسلة الأسباب الخمسة"), ladder)
    res.insight("critical", f"Proposed root cause: \"{root}\". Confirm it by asking: if we fix this, does the problem stop?",
                f"السبب الجذري المقترح: \"{root}\". تأكّد منه بالسؤال: إذا عالجناه، هل تتوقف المشكلة؟", key="root")
    if len(chain) < 3:
        res.insight("warning", "Fewer than 3 whys — the chain may stop at a symptom rather than a root cause.", "أقل من 3 مستويات؛ قد تتوقف السلسلة عند عَرَض لا عند السبب الجذري.", key="shallow")
    if len(chain) > 7:
        res.insight("info", "More than 7 whys — check that the chain has not drifted outside your control.", "أكثر من 7 مستويات؛ تحقّق من أن السلسلة لم تبتعد عن نطاق سيطرتك.", key="deep")
    if unverified:
        res.insight("warning", f"Why level(s) {', '.join(map(str, unverified))} are not verified with evidence yet.", f"المستويات {'، '.join(map(str, unverified))} غير مؤكدة بالدليل بعد.", key="unverified")
    blame = [r["answer"] for r in chain if any(w in r["answer"].casefold() for w in ("careless", "human error", "operator mistake", "forgot", "إهمال", "خطأ بشري", "نسي"))]
    if blame:
        res.insight("warning", "An answer blames a person. Ask why the process allowed the mistake — that is usually the real root cause.",
                    "إحدى الإجابات تلوم شخصًا. اسأل لماذا سمحت العملية بالخطأ؛ فهذا هو السبب الجذري الحقيقي غالبًا.", key="blame")
    return res


FIVE_WHYS_SPEC = ToolSpec("5-whys", [
    Field("answer", L("Because… (answer to why)", "لأن… (إجابة لماذا)"), "string", aliases=["why", "because", "cause", "reason", "الإجابة", "السبب", "لأن"]),
    Field("evidence", L("Evidence", "الدليل"), "string", required=False, aliases=["proof", "data", "الإثبات", "البيانات"]),
    Field("verified", L("Verified?", "مؤكد؟"), "select", required=False, default="no", options=[opt("yes", "Yes", "نعم", "y", "true", "1"), opt("no", "No", "لا", "n", "false", "0")]),
], run_five_whys, params=[Field("problem", L("Problem statement", "بيان المشكلة"), "text")], min_rows=1, engine_kind="worksheet",
    example_params={"problem": "Customer received brackets with missing welds"}, example_rows=[
        {"answer": "The robot skipped two weld points", "evidence": "Robot log 12 May", "verified": "yes"},
        {"answer": "The weld program was an old version", "evidence": "Program checksum mismatch", "verified": "yes"},
        {"answer": "The program was restored from an old backup after a crash", "evidence": "Maintenance record", "verified": "yes"},
        {"answer": "There is no version control for robot programs", "evidence": "", "verified": "no"},
        {"answer": "Program change management is not part of the maintenance procedure", "evidence": "Procedure MP-04 review", "verified": "yes"},
    ])


# --------------------------------------------------------------------------- status worksheets: 8D, PDCA, SDCA

STATUS = [opt("done", "Done", "منجز", "complete", "completed", "closed", "مكتمل", "مغلق"), opt("in_progress", "In progress", "قيد التنفيذ", "ongoing", "wip", "started", "جاري"),
          opt("open", "Not started", "لم يبدأ", "todo", "to do", "pending", "مفتوح", "معلق")]
STATUS_L = {o["value"]: o["label"] for o in STATUS}
_STATUS_W = {"done": 1.0, "in_progress": 0.5, "open": 0.0}


def status_worksheet(slug: str, phases: list[dict], phase_label: L, example_rows: list[dict], *, order_hint: L) -> ToolSpec:
    plabel = {o["value"]: o["label"] for o in phases}

    def run(rows, params, ctx) -> Result:
        today = date.today()
        by = OrderedDict((o["value"], []) for o in phases)
        for r in rows:
            by[r["phase"]].append(r)
        comp = {k: (sum(_STATUS_W[r["status"]] for r in v) / len(v) * 100 if v else None) for k, v in by.items()}
        overall = sum(_STATUS_W[r["status"]] for r in rows) / len(rows) * 100
        overdue = []
        for r in rows:
            d = (r.get("due") or "").strip()
            if d and r["status"] != "done":
                try:
                    if date.fromisoformat(d[:10]) < today:
                        overdue.append(r)
                except ValueError:
                    raise ValidationFailed([err("bad_date", f"\"{d}\" is not a date (use YYYY-MM-DD).", f"\"{d}\" ليس تاريخًا (استخدم الصيغة YYYY-MM-DD).", row=r["_row"], column="due")])
        current = next((k for k, v in comp.items() if v is None or v < 100), None)
        res = Result()
        res.metric("completion_pct", L("Overall completion", "نسبة الإنجاز الكلية"), overall, "%", 0, display=pct(overall, 0))
        res.metric("actions", L("Actions", "الإجراءات"), len(rows))
        res.metric("overdue", L("Overdue", "متأخرة"), len(overdue))
        res.metric("current_phase", L("Current stage", "المرحلة الحالية"), current or "complete", display=plabel[current] if current else L("All stages complete", "اكتملت جميع المراحل"))
        res.table("actions", L("Actions", "الإجراءات"), [
            ("phase", phase_label), ("action", L("Action", "الإجراء")), ("owner", L("Owner", "المسؤول")), ("due", L("Due", "الاستحقاق")), ("status", L("Status", "الحالة")),
        ], [{"phase": plabel[r["phase"]], "action": r["action"], "owner": r.get("owner") or "", "due": r.get("due") or "", "status": STATUS_L[r["status"]]} for r in rows])
        res.table("phases", L("Progress by stage", "التقدم حسب المرحلة"), [("phase", phase_label), ("count", L("Actions", "الإجراءات")), ("completion", L("Completion %", "الإنجاز %"))],
                  [{"phase": plabel[k], "count": len(v), "completion": round(comp[k], 1) if comp[k] is not None else None} for k, v in by.items()])
        keys = list(by)
        res.chart("progress", L("Completion by stage", "الإنجاز حسب المرحلة"), lambda lang: F.figure(
            [F.bar([plabel[k][lang] for k in keys], [round(comp[k], 1) if comp[k] is not None else 0 for k in keys], "%",
                   [F.ACCENT if comp[k] == 100 else F.AMBER if comp[k] else F.NEUTRAL for k in keys])],
            F.layout(None, F.tr(lang, "Completion %", "الإنجاز %"), height=320, legend=False, y_range=[0, 105])))
        missing = [k for k, v in by.items() if not v]
        if missing:
            res.insight("warning", f"No actions recorded for {join_names([plabel[k]['en'] for k in missing], 'en')}.", f"لا توجد إجراءات مسجلة في {join_names([plabel[k]['ar'] for k in missing], 'ar')}.", key="missing")
        if current:
            res.insight("info", f"Current stage: {plabel[current]['en']}. {order_hint['en']}", f"المرحلة الحالية: {plabel[current]['ar']}. {order_hint['ar']}", key="current")
        else:
            res.insight("positive", "All stages are complete.", "اكتملت جميع المراحل.", key="complete")
        skipped = [k for i, k in enumerate(keys) if comp[k] and any(comp[p] is None or comp[p] < 100 for p in keys[:i]) and comp[k] == 100]
        if skipped:
            res.insight("warning", f"Later stages are closed while earlier ones are still open ({join_names([plabel[k]['en'] for k in skipped], 'en')}).",
                        f"أُغلقت مراحل لاحقة بينما ما زالت مراحل سابقة مفتوحة ({join_names([plabel[k]['ar'] for k in skipped], 'ar')}).", key="order")
        if overdue:
            res.insight("critical", f"{len(overdue)} action(s) are overdue: {join_names([r['action'] for r in overdue[:3]], 'en')}.",
                        f"{len(overdue)} إجراء متأخر: {join_names([r['action'] for r in overdue[:3]], 'ar')}.", key="overdue")
        return res

    return ToolSpec(slug, [
        Field("phase", phase_label, "select", options=phases, aliases=["stage", "discipline", "step", "المرحلة", "الخطوة"]),
        Field("action", L("Action / content", "الإجراء / المحتوى"), "string", aliases=["task", "description", "activity", "المهمة", "النشاط", "الوصف"]),
        Field("owner", L("Owner", "المسؤول"), "string", required=False, aliases=["responsible", "who", "المالك"]),
        Field("due", L("Due date (YYYY-MM-DD)", "تاريخ الاستحقاق (YYYY-MM-DD)"), "string", required=False, aliases=["due date", "deadline", "date", "الموعد", "التاريخ"]),
        Field("status", L("Status", "الحالة"), "select", options=STATUS, aliases=["state", "progress", "الوضع"]),
    ], run, min_rows=1, engine_kind="worksheet", example_rows=example_rows)


EIGHT_D = [opt("d0", "D0 Prepare", "D0 التحضير", "d0", "prepare", "plan"), opt("d1", "D1 Team", "D1 الفريق", "d1", "team"),
           opt("d2", "D2 Describe problem", "D2 وصف المشكلة", "d2", "problem", "describe"), opt("d3", "D3 Contain", "D3 الاحتواء", "d3", "containment", "contain"),
           opt("d4", "D4 Root cause", "D4 السبب الجذري", "d4", "root cause"), opt("d5", "D5 Choose corrective action", "D5 اختيار الإجراء التصحيحي", "d5", "corrective action"),
           opt("d6", "D6 Implement and validate", "D6 التنفيذ والتحقق", "d6", "implement", "validate"), opt("d7", "D7 Prevent recurrence", "D7 منع التكرار", "d7", "prevent"),
           opt("d8", "D8 Recognise team", "D8 تقدير الفريق", "d8", "recognize", "congratulate", "close")]
EIGHT_D_SPEC = status_worksheet("8d", EIGHT_D, L("Discipline", "المرحلة"), order_hint=L(
    "Containment (D3) must protect the customer before root cause work finishes.", "يجب أن يحمي الاحتواء (D3) العميل قبل انتهاء تحليل السبب الجذري."), example_rows=[
    {"phase": "D1 Team", "action": "Form team: quality, production, maintenance", "owner": "QM", "due": "2026-09-01", "status": "Done"},
    {"phase": "D2 Describe problem", "action": "IS/IS NOT for missing welds", "owner": "QE", "due": "2026-09-02", "status": "Done"},
    {"phase": "D3 Contain", "action": "100% check of stock and in-transit parts", "owner": "QE", "due": "2026-09-03", "status": "Done"},
    {"phase": "D4 Root cause", "action": "5 Whys on robot program restore", "owner": "QE", "due": "2026-09-10", "status": "Done"},
    {"phase": "D5 Choose corrective action", "action": "Introduce program version control", "owner": "Maintenance", "due": "2026-09-15", "status": "In progress"},
    {"phase": "D6 Implement and validate", "action": "Validate 3 weeks with zero escapes", "owner": "QE", "due": "2026-10-15", "status": "Not started"},
    {"phase": "D7 Prevent recurrence", "action": "Update MP-04 and train technicians", "owner": "Maintenance", "due": "2026-10-30", "status": "Not started"},
])

PDCA = [opt("plan", "Plan", "خطط", "p", "planning", "التخطيط"), opt("do", "Do", "نفّذ", "d", "implement", "التنفيذ", "نفذ"),
        opt("check", "Check", "تحقّق", "c", "study", "verify", "التحقق", "تحقق"), opt("act", "Act", "صحّح وعمّم", "a", "adjust", "standardise", "التعميم", "صحح")]
PDCA_SPEC = status_worksheet("pdca", PDCA, L("Phase", "المرحلة"), order_hint=L("Do not standardise (Act) before the Check phase confirms the result.",
                                                                              "لا تعمّم (صحّح وعمّم) قبل أن تؤكد مرحلة التحقق النتيجة."), example_rows=[
    {"phase": "Plan", "action": "Baseline scrap rate and set 2% target", "owner": "QE", "due": "2026-08-01", "status": "Done"},
    {"phase": "Plan", "action": "Choose vent modification as countermeasure", "owner": "Team", "due": "2026-08-05", "status": "Done"},
    {"phase": "Do", "action": "Trial on mould 7 for two weeks", "owner": "Tooling", "due": "2026-08-20", "status": "Done"},
    {"phase": "Check", "action": "Compare scrap before vs. after", "owner": "QE", "due": "2026-09-01", "status": "In progress"},
    {"phase": "Act", "action": "Roll out to moulds 1–12 if confirmed", "owner": "Tooling", "due": "2026-10-01", "status": "Not started"},
])

SDCA = [opt("standardize", "Standardise", "وحّد", "s", "standard", "standardise", "التوحيد", "وحد"), opt("do", "Do", "نفّذ", "d", "apply", "التنفيذ", "نفذ"),
        opt("check", "Check", "تحقّق", "c", "audit", "verify", "التحقق", "تحقق"), opt("act", "Act", "صحّح", "a", "adjust", "correct", "التصحيح", "صحح")]
SDCA_SPEC = status_worksheet("sdca", SDCA, L("Phase", "المرحلة"), order_hint=L("Keep checking adherence until the standard is stable, then move to PDCA for the next improvement.",
                                                                              "واصل التحقق من الالتزام حتى يستقر المعيار، ثم انتقل إلى PDCA للتحسين التالي."), example_rows=[
    {"phase": "Standardise", "action": "Publish new mould start-up standard", "owner": "Engineering", "due": "2026-09-01", "status": "Done"},
    {"phase": "Do", "action": "Train all setters on the standard", "owner": "Training", "due": "2026-09-10", "status": "Done"},
    {"phase": "Check", "action": "Weekly layered audit of start-ups", "owner": "Supervisors", "due": "2026-10-01", "status": "In progress"},
    {"phase": "Act", "action": "Update standard from audit findings", "owner": "Engineering", "due": "2026-10-15", "status": "Not started"},
])


# --------------------------------------------------------------------------- control plan

CLASS = [opt("critical", "Critical (safety/regulatory)", "حرجة (سلامة/تنظيمية)", "cc", "critical", "حرج"), opt("significant", "Significant", "مهمة", "sc", "significant", "مهم"),
         opt("standard", "Standard", "عادية", "std", "normal", "عادي")]
CP_FIELDS = ["specification", "method", "sample_size", "frequency", "reaction_plan"]


def run_control_plan(rows, params, ctx) -> Result:
    out = []
    for r in rows:
        missing = [f for f in CP_FIELDS if not str(r.get(f) or "").strip()]
        out.append({**r, "missing": missing, "complete": (len(CP_FIELDS) - len(missing)) / len(CP_FIELDS) * 100})
    names = {f.key: f.label for f in CONTROL_PLAN_SPEC.columns}
    overall = sum(o["complete"] for o in out) / len(out)
    crit_gaps = [o for o in out if (o.get("char_class") or "standard") in ("critical", "significant") and o["missing"]]
    res = Result()
    res.metric("characteristics", L("Characteristics controlled", "الخصائص المضبوطة"), len(out))
    res.metric("completeness_pct", L("Plan completeness", "اكتمال الخطة"), overall, "%", 0, display=pct(overall, 0))
    res.metric("critical_count", L("Critical / significant characteristics", "الخصائص الحرجة / المهمة"), sum((o.get("char_class") or "standard") != "standard" for o in out))
    res.metric("critical_gaps", L("Critical rows with gaps", "صفوف حرجة بها نقص"), len(crit_gaps))
    cls = {o["value"]: o["label"] for o in CLASS}
    res.table("plan", L("Control plan", "خطة الضبط"), [
        ("process_step", names["process_step"]), ("characteristic", names["characteristic"]), ("char_class", names["char_class"]), ("specification", names["specification"]),
        ("method", names["method"]), ("sample_size", names["sample_size"]), ("frequency", names["frequency"]), ("reaction_plan", names["reaction_plan"]),
        ("complete", L("Complete %", "الاكتمال %")), ("gaps", L("Missing", "الناقص")),
    ], [{**{k: o.get(k) or "" for k in ("process_step", "characteristic", "specification", "method", "sample_size", "frequency", "reaction_plan")},
         "char_class": cls[o.get("char_class") or "standard"], "complete": round(o["complete"]),
         "gaps": L(", ".join(names[m]["en"] for m in o["missing"]), "، ".join(names[m]["ar"] for m in o["missing"]))} for o in out])
    steps: OrderedDict[str, list[float]] = OrderedDict()
    for o in out:
        steps.setdefault(o["process_step"], []).append(o["complete"])
    res.chart("completeness", L("Completeness by process step", "الاكتمال حسب خطوة العملية"), lambda lang: F.figure(
        [F.bar(list(steps), [round(sum(v) / len(v), 1) for v in steps.values()], "%", [F.ACCENT if sum(v) / len(v) == 100 else F.AMBER for v in steps.values()])],
        F.layout(None, F.tr(lang, "Complete %", "الاكتمال %"), height=300, legend=False, y_range=[0, 105])))
    if crit_gaps:
        res.insight("critical", f"{len(crit_gaps)} critical/significant characteristic(s) are not fully controlled: {join_names([o['characteristic'] for o in crit_gaps[:4]], 'en')}.",
                    f"{len(crit_gaps)} من الخصائص الحرجة/المهمة غير مضبوطة بالكامل: {join_names([o['characteristic'] for o in crit_gaps[:4]], 'ar')}.", key="critical")
    no_reaction = [o for o in out if "reaction_plan" in o["missing"]]
    if no_reaction:
        res.insight("warning", f"{len(no_reaction)} row(s) have no reaction plan — operators will not know what to do when out of spec.",
                    f"{len(no_reaction)} صف بلا خطة استجابة؛ لن يعرف العاملون ما يجب فعله عند الخروج عن المواصفة.", key="reaction")
    if overall == 100:
        res.insight("positive", "Every row has specification, method, sample, frequency and reaction plan.", "كل صف يتضمن المواصفة والطريقة والعينة والتكرار وخطة الاستجابة.", key="complete")
    return res


CONTROL_PLAN_SPEC = ToolSpec("control-plan", [
    Field("process_step", L("Process step", "خطوة العملية"), "string", aliases=["operation", "process", "step", "العملية", "الخطوة"]),
    Field("characteristic", L("Characteristic", "الخاصية"), "string", aliases=["product characteristic", "process characteristic", "feature", "الخاصية"]),
    Field("char_class", L("Classification", "التصنيف"), "select", required=False, default="standard", options=CLASS, aliases=["class", "special characteristic", "التصنيف"]),
    Field("specification", L("Specification / tolerance", "المواصفة / التفاوت"), "string", required=False, aliases=["spec", "tolerance", "المواصفة", "التفاوت"]),
    Field("method", L("Measurement method", "طريقة القياس"), "string", required=False, aliases=["evaluation", "gauge", "technique", "الطريقة", "أداة القياس"]),
    Field("sample_size", L("Sample size", "حجم العينة"), "string", required=False, aliases=["sample", "n", "العينة"]),
    Field("frequency", L("Frequency", "التكرار"), "string", required=False, aliases=["freq", "how often", "التكرار"]),
    Field("reaction_plan", L("Reaction plan", "خطة الاستجابة"), "string", required=False, aliases=["reaction", "action", "الاستجابة", "الإجراء"]),
], run_control_plan, min_rows=1, engine_kind="worksheet", example_rows=[
    {"process_step": "Stamping", "characteristic": "Hole diameter", "char_class": "Significant", "specification": "8.0 ± 0.1 mm", "method": "Go/no-go pin",
     "sample_size": "5", "frequency": "Every 2 h", "reaction_plan": "Stop, quarantine since last OK check"},
    {"process_step": "Welding", "characteristic": "Weld nugget size", "char_class": "Critical", "specification": "≥ 5 mm", "method": "Chisel test",
     "sample_size": "1", "frequency": "Start of shift", "reaction_plan": ""},
    {"process_step": "Painting", "characteristic": "Film thickness", "char_class": "Standard", "specification": "60–90 µm", "method": "Film gauge",
     "sample_size": "5", "frequency": "Every 4 h", "reaction_plan": "Adjust gun pressure, re-check"},
    {"process_step": "Assembly", "characteristic": "Bolt torque", "char_class": "Critical", "specification": "25 ± 2 Nm", "method": "", "sample_size": "",
     "frequency": "", "reaction_plan": ""},
])
