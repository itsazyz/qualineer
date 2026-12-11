"""Risk tools: DFMEA (40), PFMEA (41), risk matrix (39), fault tree (33), event tree (34)."""
from __future__ import annotations

import itertools
import math
from collections import defaultdict

from . import figures as F
from .base import Field, L, Result, ToolSpec, ValidationFailed, err, fail, fmt, join_names, num, opt


# --------------------------------------------------------------------------- FMEA

def _fmea_run(kind: str):
    item_label = L("Process step", "خطوة العملية") if kind == "pfmea" else L("Item / function", "البند / الوظيفة")

    def run(rows, params, ctx) -> Result:
        threshold = float(params.get("rpn_threshold") or 100)
        sev_limit = int(params.get("severity_limit") or 9)
        items = []
        for r in rows:
            rpn = int(r["severity"] * r["occurrence"] * r["detection"])
            items.append({**r, "rpn": rpn})
        items.sort(key=lambda r: (-r["severity"] if r["severity"] >= sev_limit else 0, -r["rpn"], r["_row"]))
        ranked = sorted(items, key=lambda r: (-r["rpn"], -r["severity"], r["_row"]))
        for i, r in enumerate(ranked, start=1):
            r["rank"] = i
        above = [r for r in items if r["rpn"] >= threshold]
        high_sev = [r for r in items if r["severity"] >= sev_limit]
        needs = {id(r) for r in above + high_sev}
        res = Result()
        res.metric("failure_modes", L("Failure modes", "أنماط الفشل"), len(items))
        res.metric("max_rpn", L("Highest RPN", "أعلى رقم أولوية للمخاطر"), ranked[0]["rpn"])
        res.metric("mean_rpn", L("Average RPN", "متوسط رقم أولوية المخاطر"), sum(r["rpn"] for r in items) / len(items), digits=1)
        res.metric("above_threshold", L(f"RPN ≥ {fmt(threshold)}", f"رقم الأولوية ≥ {fmt(threshold)}"), len(above))
        res.metric("high_severity", L(f"Severity ≥ {sev_limit}", f"الشدة ≥ {sev_limit}"), len(high_sev))
        res.metric("actions_needed", L("Rows needing action", "صفوف تحتاج إلى إجراء"), len(needs))
        no_action = [r for r in items if id(r) in needs and not (r.get("action") or "").strip()]
        res.metric("missing_actions", L("Priority rows without an action", "صفوف ذات أولوية بلا إجراء"), len(no_action))
        res.table("fmea", L("FMEA worksheet ranked by RPN", "ورقة FMEA مرتبة حسب رقم الأولوية"), [
            ("rank", L("Rank", "الترتيب")), ("item", item_label), ("failure_mode", L("Failure mode", "نمط الفشل")), ("effect", L("Effect", "الأثر")),
            ("severity", L("S", "الشدة")), ("cause", L("Cause", "السبب")), ("occurrence", L("O", "الحدوث")), ("controls", L("Current controls", "الضوابط الحالية")),
            ("detection", L("D", "الاكتشاف")), ("rpn", L("RPN", "RPN")), ("priority", L("Priority", "الأولوية")), ("action", L("Recommended action", "الإجراء الموصى به")),
        ], [{"rank": r["rank"], "item": r["item"], "failure_mode": r["failure_mode"], "effect": r.get("effect") or "", "severity": r["severity"],
             "cause": r.get("cause") or "", "occurrence": r["occurrence"], "controls": r.get("controls") or "", "detection": r["detection"], "rpn": r["rpn"],
             "priority": (L("High severity", "شدة عالية") if r["severity"] >= sev_limit else L("High RPN", "رقم أولوية عالٍ")) if id(r) in needs else L("Monitor", "متابعة"),
             "action": r.get("action") or ""} for r in ranked])
        top = ranked[:10]

        def pareto(lang):
            labels = [F.short(f"{r['rank']}. {r['failure_mode']}", 30) for r in top]
            colors = [F.DANGER if r["severity"] >= sev_limit else F.AMBER if r["rpn"] >= threshold else F.NEUTRAL for r in top]
            lay = F.layout(None, "RPN", height=360, legend=False, x_tickangle=-30)
            return F.figure([F.bar(labels, [r["rpn"] for r in top], "RPN", colors)], F.with_lines(lay, F.hline(threshold, F.AMBER, f"RPN {fmt(threshold)}")))

        def matrix(lang):
            z = [[0] * 10 for _ in range(10)]
            for r in items:
                z[int(r["severity"]) - 1][int(r["occurrence"]) - 1] += 1
            text = [[str(v) if v else "" for v in row] for row in z]
            risk = [[(s + 1) * (o + 1) for o in range(10)] for s in range(10)]
            hm = F.heatmap(risk, [str(i) for i in range(1, 11)], [str(i) for i in range(1, 11)], "S×O", text=text,
                           colorscale=[[0, "#EEF4F0"], [0.35, "#F3DFA2"], [0.7, "#F0B27A"], [1, "#E8857A"]], zmin=1, zmax=100)
            return F.figure([hm], F.layout(F.tr(lang, "Occurrence", "الحدوث"), F.tr(lang, "Severity", "الشدة"), height=380, legend=False, x_type="category", y_type="category"))

        res.chart("rpn_pareto", L("Top risks by RPN", "أعلى المخاطر حسب رقم الأولوية"), pareto)
        res.chart("criticality", L("Severity × occurrence matrix (count of failure modes)", "مصفوفة الشدة × الحدوث (عدد أنماط الفشل)"), matrix)
        t0 = ranked[0]
        res.insight("critical", f"Highest risk: \"{t0['failure_mode']}\" at {t0['item']} (RPN {t0['rpn']} = S{t0['severity']} × O{t0['occurrence']} × D{t0['detection']}).",
                    f"أعلى خطر: \"{t0['failure_mode']}\" في {t0['item']} (رقم الأولوية {t0['rpn']} = الشدة {t0['severity']} × الحدوث {t0['occurrence']} × الاكتشاف {t0['detection']}).", key="top")
        if high_sev:
            res.insight("critical", f"{len(high_sev)} failure mode(s) have severity ≥ {sev_limit}: act on these regardless of RPN ({join_names([r['failure_mode'] for r in high_sev[:4]], 'en')}).",
                        f"{len(high_sev)} من أنماط الفشل شدتها ≥ {sev_limit}: يجب اتخاذ إجراء بشأنها بغض النظر عن رقم الأولوية ({join_names([r['failure_mode'] for r in high_sev[:4]], 'ar')}).", key="severity")
        if no_action:
            res.insight("warning", f"{len(no_action)} priority row(s) have no recommended action yet.", f"{len(no_action)} من الصفوف ذات الأولوية لا يوجد لها إجراء موصى به بعد.", key="missing_actions")
        poor_detection = [r for r in items if r["detection"] >= 7]
        if poor_detection:
            res.insight("info", f"{len(poor_detection)} failure mode(s) are hard to detect (D ≥ 7) — consider error-proofing or better inspection.",
                        f"{len(poor_detection)} من أنماط الفشل يصعب اكتشافها (الاكتشاف ≥ 7)؛ فكّر في منع الخطأ أو تحسين الفحص.", key="detection")
        res.insight("info", "RPN ranks risk but is not a complete priority rule: always review severity first.",
                    "يرتب رقم الأولوية المخاطر لكنه ليس قاعدة أولوية كاملة؛ راجع الشدة أولًا دائمًا.", key="rpn_note")
        return res

    return run


def _fmea_columns(kind: str) -> list[Field]:
    scale = dict(type="integer", min=1, max=10)
    return [
        Field("item", L("Process step", "خطوة العملية") if kind == "pfmea" else L("Item / function", "البند / الوظيفة"), "string",
              aliases=["step", "process step", "operation", "function", "component", "item", "الخطوة", "العملية", "الوظيفة", "المكون"]),
        Field("failure_mode", L("Failure mode", "نمط الفشل"), "string", aliases=["failure", "mode", "potential failure mode", "الفشل", "نمط الفشل المحتمل"]),
        Field("effect", L("Effect of failure", "أثر الفشل"), "string", required=False, aliases=["effect", "effects", "الأثر"]),
        Field("severity", L("Severity (1–10)", "الشدة (1–10)"), **scale, aliases=["s", "sev", "الشدة"]),
        Field("cause", L("Cause", "السبب"), "string", required=False, aliases=["causes", "mechanism", "الأسباب"]),
        Field("occurrence", L("Occurrence (1–10)", "الحدوث (1–10)"), **scale, aliases=["o", "occ", "الحدوث"]),
        Field("controls", L("Current controls", "الضوابط الحالية"), "string", required=False, aliases=["controls", "current controls", "detection controls", "الضوابط"]),
        Field("detection", L("Detection (1–10)", "الاكتشاف (1–10)"), **scale, aliases=["d", "det", "الاكتشاف"]),
        Field("action", L("Recommended action", "الإجراء الموصى به"), "string", required=False, aliases=["actions", "recommended actions", "الإجراء", "الإجراءات"]),
    ]


FMEA_PARAMS = [
    Field("rpn_threshold", L("RPN action threshold", "حد رقم الأولوية لاتخاذ إجراء"), "number", required=False, min=1, max=1000, default=100),
    Field("severity_limit", L("Severity that always needs action", "الشدة التي تستوجب إجراءً دائمًا"), "integer", required=False, min=5, max=10, default=9),
]

PFMEA_SPEC = ToolSpec("pfmea", _fmea_columns("pfmea"), _fmea_run("pfmea"), params=FMEA_PARAMS, min_rows=1, engine_kind="calculation",
                      example_params={"rpn_threshold": 100, "severity_limit": 9}, example_rows=[
        {"item": "Spot welding", "failure_mode": "Weak weld nugget", "effect": "Joint separates in service", "severity": 9, "cause": "Electrode tip wear", "occurrence": 4,
         "controls": "Destructive test 1/shift", "detection": 6, "action": "Automatic tip-dressing counter"},
        {"item": "Spot welding", "failure_mode": "Missing weld", "effect": "Reduced body stiffness", "severity": 8, "cause": "Robot program skipped point", "occurrence": 2,
         "controls": "Visual check", "detection": 7, "action": ""},
        {"item": "Painting", "failure_mode": "Thin paint film", "effect": "Corrosion complaint", "severity": 6, "cause": "Gun pressure drift", "occurrence": 5,
         "controls": "Film gauge 5 pcs/shift", "detection": 4, "action": "Pressure alarm"},
        {"item": "Assembly", "failure_mode": "Bolt under-torqued", "effect": "Loose bracket, noise", "severity": 7, "cause": "Tool not calibrated", "occurrence": 3,
         "controls": "Torque audit", "detection": 5, "action": ""},
        {"item": "Labelling", "failure_mode": "Wrong label", "effect": "Shipment to wrong customer", "severity": 5, "cause": "Manual label selection", "occurrence": 4,
         "controls": "Barcode scan", "detection": 2, "action": ""},
    ])

DFMEA_SPEC = ToolSpec("dfmea", _fmea_columns("dfmea"), _fmea_run("dfmea"), params=FMEA_PARAMS, min_rows=1,
                      example_params={"rpn_threshold": 100, "severity_limit": 9}, example_rows=[
        {"item": "Battery housing — contain cells", "failure_mode": "Cracks under vibration", "effect": "Electrolyte leak", "severity": 9, "cause": "Wall too thin at rib",
         "occurrence": 3, "controls": "Vibration test on prototypes", "detection": 5, "action": "Increase wall to 2.5 mm"},
        {"item": "Seal — keep water out", "failure_mode": "Seal compression set", "effect": "Water ingress", "severity": 8, "cause": "Material choice", "occurrence": 4,
         "controls": "Heat-ageing test", "detection": 4, "action": ""},
        {"item": "Connector — carry current", "failure_mode": "Pin overheats", "effect": "Loss of power", "severity": 7, "cause": "Undersized contact area", "occurrence": 3,
         "controls": "Thermal simulation", "detection": 3, "action": ""},
        {"item": "Cover — user access", "failure_mode": "Clip breaks on opening", "effect": "Cover cannot close", "severity": 4, "cause": "Sharp corner at clip root",
         "occurrence": 5, "controls": "Snap-fit calculation", "detection": 4, "action": "Add 0.5 mm radius"},
    ])


# --------------------------------------------------------------------------- risk matrix

def band(score: float) -> str:
    if score <= 4:
        return "low"
    if score <= 9:
        return "medium"
    if score <= 16:
        return "high"
    return "critical"


BAND_L = {"low": L("Low", "منخفض"), "medium": L("Medium", "متوسط"), "high": L("High", "مرتفع"), "critical": L("Critical", "حرج")}


def run_risk_matrix(rows, params, ctx) -> Result:
    items = [{**r, "score": int(r["likelihood"] * r["severity"]), "band": band(r["likelihood"] * r["severity"])} for r in rows]
    items.sort(key=lambda r: (-r["score"], -r["severity"], r["_row"]))
    counts = defaultdict(int)
    for r in items:
        counts[r["band"]] += 1
    res = Result()
    res.metric("risks", L("Risks", "المخاطر"), len(items))
    for b in ("critical", "high", "medium", "low"):
        res.metric(f"{b}_count", BAND_L[b], counts[b])
    res.metric("max_score", L("Highest score", "أعلى درجة"), items[0]["score"])
    res.table("risks", L("Risk register", "سجل المخاطر"), [
        ("risk", L("Risk", "الخطر")), ("likelihood", L("Likelihood", "الاحتمالية")), ("severity", L("Impact", "الأثر")), ("score", L("Score", "الدرجة")),
        ("band", L("Level", "المستوى")), ("owner", L("Owner", "المسؤول")), ("mitigation", L("Mitigation", "إجراء التخفيف")),
    ], [{"risk": r["risk"], "likelihood": r["likelihood"], "severity": r["severity"], "score": r["score"], "band": BAND_L[r["band"]],
         "owner": r.get("owner") or "", "mitigation": r.get("mitigation") or ""} for r in items])

    def build(lang):
        z = [[(l) * (s) for l in range(1, 6)] for s in range(1, 6)]
        cell = defaultdict(list)
        for i, r in enumerate(items):
            cell[(int(r["severity"]), int(r["likelihood"]))].append(str(i + 1))
        text = [[", ".join(cell[(s, l)][:6]) for l in range(1, 6)] for s in range(1, 6)]
        scale = [[0, RISK_LOW], [0.145, RISK_LOW], [0.15, RISK_MED], [0.35, RISK_MED], [0.355, RISK_HIGH], [0.7, RISK_HIGH], [0.71, RISK_CRIT], [1, RISK_CRIT]]
        hm = F.heatmap(z, [str(i) for i in range(1, 6)], [str(i) for i in range(1, 6)], "risk", text=text, colorscale=scale, zmin=1, zmax=25)
        return F.figure([hm], F.layout(F.tr(lang, "Likelihood", "الاحتمالية"), F.tr(lang, "Impact", "الأثر"), height=400, legend=False, x_type="category", y_type="category"))

    res.chart("matrix", L("Risk matrix (numbers are register rows)", "مصفوفة المخاطر (الأرقام هي صفوف السجل)"), build)
    crit = [r for r in items if r["band"] == "critical"]
    if crit:
        res.insight("critical", f"{len(crit)} critical risk(s): {join_names([r['risk'] for r in crit[:4]], 'en')}. These need immediate mitigation and an owner.",
                    f"{len(crit)} خطر حرج: {join_names([r['risk'] for r in crit[:4]], 'ar')}. تحتاج إلى تخفيف فوري ومسؤول محدد.", key="critical")
    unowned = [r for r in items if r["band"] in ("critical", "high") and not (r.get("owner") or "").strip()]
    if unowned:
        res.insight("warning", f"{len(unowned)} high or critical risk(s) have no owner.", f"{len(unowned)} من المخاطر المرتفعة أو الحرجة بلا مسؤول.", key="owner")
    res.insight("info", f"Distribution: {counts['critical']} critical, {counts['high']} high, {counts['medium']} medium, {counts['low']} low.",
                f"التوزيع: {counts['critical']} حرج، {counts['high']} مرتفع، {counts['medium']} متوسط، {counts['low']} منخفض.", key="distribution")
    return res


RISK_LOW, RISK_MED, RISK_HIGH, RISK_CRIT = F.RISK_COLORS["low"], F.RISK_COLORS["medium"], F.RISK_COLORS["high"], F.RISK_COLORS["critical"]

RISK_MATRIX_SPEC = ToolSpec("risk-matrix", [
    Field("risk", L("Risk", "الخطر"), "string", aliases=["hazard", "description", "event", "الخطر", "الوصف", "الحدث"]),
    Field("likelihood", L("Likelihood (1–5)", "الاحتمالية (1–5)"), "integer", min=1, max=5, aliases=["probability", "l", "p", "الاحتمال"]),
    Field("severity", L("Impact (1–5)", "الأثر (1–5)"), "integer", min=1, max=5, aliases=["impact", "consequence", "s", "i", "الشدة", "العاقبة"]),
    Field("owner", L("Owner", "المسؤول"), "string", required=False, aliases=["responsible", "المالك"]),
    Field("mitigation", L("Mitigation", "إجراء التخفيف"), "string", required=False, aliases=["action", "control", "الإجراء"]),
], run_risk_matrix, min_rows=1, example_rows=[
    {"risk": "Key supplier delivers late", "likelihood": 4, "severity": 4, "owner": "Purchasing", "mitigation": "Qualify second source"},
    {"risk": "Calibration lapse on CMM", "likelihood": 2, "severity": 4, "owner": "Metrology", "mitigation": "Recall system"},
    {"risk": "Operator injury at press", "likelihood": 2, "severity": 5, "owner": "", "mitigation": "Light curtain"},
    {"risk": "Customer spec change", "likelihood": 3, "severity": 3, "owner": "Engineering", "mitigation": ""},
    {"risk": "IT outage stops MES", "likelihood": 2, "severity": 2, "owner": "IT", "mitigation": "Offline procedure"},
    {"risk": "Resin price increase", "likelihood": 5, "severity": 4, "owner": "", "mitigation": ""},
])


# --------------------------------------------------------------------------- fault tree analysis

GATES = [opt("and", "AND", "و (AND)", "&", "و", "all"), opt("or", "OR", "أو (OR)", "|", "أو", "any")]


def run_fta(rows, params, ctx) -> Result:
    nodes = {}
    for r in rows:
        nid = r["id"].strip()
        if nid in nodes:
            raise ValidationFailed([err("duplicate_id", f"Event ID \"{nid}\" is used twice.", f"معرّف الحدث \"{nid}\" مستخدم مرتين.", row=r["_row"], column="id")])
        nodes[nid] = r
    children = defaultdict(list)
    tops = []
    errors = []
    for nid, r in nodes.items():
        parent = (r.get("parent") or "").strip()
        if not parent:
            tops.append(nid)
        elif parent not in nodes:
            errors.append(err("unknown_parent", f"Parent \"{parent}\" does not exist.", f"الحدث الأب \"{parent}\" غير موجود.", row=r["_row"], column="parent"))
        else:
            children[parent].append(nid)
    if len(tops) != 1:
        errors.append(err("top_event", f"There must be exactly one top event (a row with no parent); found {len(tops)}.",
                          f"يجب أن يوجد حدث قمة واحد فقط (صف بلا أب)؛ الموجود {len(tops)}."))
    for nid, r in nodes.items():
        if children[nid]:
            if not r.get("gate"):
                errors.append(err("gate_missing", f"\"{nid}\" has children, so it needs a gate (AND/OR).", f"للحدث \"{nid}\" أحداث فرعية، فيلزمه بوابة (AND/OR).", row=r["_row"], column="gate"))
        elif r.get("probability") is None:
            errors.append(err("probability_missing", f"Basic event \"{nid}\" needs a probability.", f"الحدث الأساسي \"{nid}\" يحتاج إلى احتمال.", row=r["_row"], column="probability"))
    if errors:
        raise ValidationFailed(errors)
    top = tops[0]
    prob: dict[str, float] = {}
    visiting: set[str] = set()

    def calc(nid: str) -> float:
        if nid in prob:
            return prob[nid]
        if nid in visiting:
            raise ValidationFailed([err("cycle", f"The tree has a loop at \"{nid}\".", f"الشجرة تحتوي على حلقة عند \"{nid}\".")])
        visiting.add(nid)
        kids = children[nid]
        if not kids:
            p = float(nodes[nid]["probability"])
        elif nodes[nid]["gate"] == "and":
            p = math.prod(calc(k) for k in kids)
        else:
            p = 1 - math.prod(1 - calc(k) for k in kids)
        visiting.discard(nid)
        prob[nid] = p
        return p

    p_top = calc(top)
    if len(prob) != len(nodes):
        orphans = [n for n in nodes if n not in prob]
        fail("unreachable", f"Events not connected to the top event: {', '.join(orphans[:5])}.", f"أحداث غير متصلة بحدث القمة: {'، '.join(orphans[:5])}.")

    def cut_sets(nid: str) -> list[frozenset]:
        kids = children[nid]
        if not kids:
            return [frozenset([nid])]
        if nodes[nid]["gate"] == "or":
            sets = [s for k in kids for s in cut_sets(k)]
        else:
            sets = [frozenset().union(*combo) for combo in itertools.product(*(cut_sets(k) for k in kids))]
            if len(sets) > 5000:
                fail("tree_too_large", "The tree is too large for cut-set analysis.", "الشجرة أكبر من أن تُحلل مجموعات القطع لها.")
        minimal = []
        for s in sorted(set(sets), key=len):
            if not any(m <= s for m in minimal):
                minimal.append(s)
        return minimal

    mcs = cut_sets(top)
    basics = [n for n in nodes if not children[n]]
    mcs_sorted = sorted(mcs, key=lambda s: -math.prod(prob[e] for e in s))
    cs_rows = []
    for s in mcs_sorted:
        p = math.prod(prob[e] for e in s)
        cs_rows.append({"cut_set": " + ".join(sorted(s)), "order": len(s), "probability": p, "share": p / p_top * 100 if p_top else 0})
    fv = {b: (sum(r["probability"] for r, s in zip(cs_rows, mcs_sorted) if b in s) / p_top if p_top else 0.0) for b in basics}
    res = Result()
    res.metric("top_probability", L("Top event probability", "احتمال حدث القمة"), p_top, digits=6, display=f"{p_top:.3e}" if p_top < 0.001 else f"{p_top:.4f}")
    res.metric("basic_events", L("Basic events", "الأحداث الأساسية"), len(basics))
    res.metric("cut_sets", L("Minimal cut sets", "مجموعات القطع الدنيا"), len(mcs))
    singles = [r for r in cs_rows if r["order"] == 1]
    res.metric("single_points", L("Single-point failures", "نقاط الفشل المنفردة"), len(singles))
    res.table("events", L("Events", "الأحداث"), [
        ("id", L("ID", "المعرّف")), ("description", L("Description", "الوصف")), ("parent", L("Parent", "الأب")), ("gate", L("Gate", "البوابة")),
        ("probability", L("Probability", "الاحتمال")), ("importance", L("Importance (Fussell-Vesely)", "الأهمية (فوسيل-فيسلي)")),
    ], [{"id": n, "description": nodes[n].get("description") or "", "parent": nodes[n].get("parent") or "", "gate": (nodes[n].get("gate") or "").upper(),
         "probability": prob[n], "importance": round(fv[n], 4) if n in fv else None} for n in nodes])
    res.table("cut_sets", L("Minimal cut sets", "مجموعات القطع الدنيا"), [
        ("cut_set", L("Cut set", "مجموعة القطع")), ("order", L("Order", "الرتبة")), ("probability", L("Probability", "الاحتمال")), ("share", L("Share of top %", "الحصة من القمة %")),
    ], [{**r, "share": round(r["share"], 2)} for r in cs_rows[:50]])
    sub = {n: f"{(nodes[n].get('gate') or '').upper() + ' · ' if children[n] else ''}p={prob[n]:.2g}" for n in nodes}
    res.chart("tree", L("Fault tree", "شجرة الأعطال"), lambda lang: F.tree_figure(
        [(n, f"{n}: {nodes[n].get('description') or ''}".strip(": "), (nodes[n].get("parent") or None)) for n in nodes],
        highlight={next(iter(s)) for s in mcs if len(s) == 1}, sublabels=sub))
    ranked = sorted(fv.items(), key=lambda kv: -kv[1])[:8]
    res.chart("importance", L("Basic event importance", "أهمية الأحداث الأساسية"), lambda lang: F.figure(
        [F.bar([k for k, _ in ranked], [v for _, v in ranked], "FV", F.ACCENT)], F.layout(None, F.tr(lang, "Fussell-Vesely importance", "أهمية فوسيل-فيسلي"), height=300, legend=False)))
    res.insight("critical" if p_top > 1e-3 else "info", f"Top event probability: {num(p_top, 3)}.", f"احتمال حدث القمة: {num(p_top, 3)}.", key="top")
    if singles:
        res.insight("critical", f"Single-point failures (one event alone causes the top event): {', '.join(r['cut_set'] for r in singles[:5])}. Add redundancy or barriers.",
                    f"نقاط فشل منفردة (حدث واحد يسبب حدث القمة وحده): {'، '.join(r['cut_set'] for r in singles[:5])}. أضف تكرارًا أو حواجز.", key="spof")
    if ranked:
        res.insight("info", f"Most important basic event: {ranked[0][0]} (contributes to {ranked[0][1] * 100:.0f}% of the top-event probability).",
                    f"أهم حدث أساسي: {ranked[0][0]} (يسهم في {ranked[0][1] * 100:.0f}% من احتمال حدث القمة).", key="importance")
    res.insight("info", "Probabilities assume independent basic events.", "تفترض الاحتمالات استقلال الأحداث الأساسية.", key="assumption")
    return res


FTA_SPEC = ToolSpec("fta", [
    Field("id", L("Event ID", "معرّف الحدث"), "string", aliases=["event", "event id", "code", "الحدث", "الرمز"]),
    Field("description", L("Description", "الوصف"), "string", required=False, aliases=["name", "event description", "الاسم"]),
    Field("parent", L("Parent event ID", "معرّف الحدث الأب"), "string", required=False, aliases=["parent id", "under", "الأب"]),
    Field("gate", L("Gate (for events with children)", "البوابة (للأحداث التي لها فروع)"), "select", required=False, options=GATES, aliases=["logic", "gate type", "المنطق"]),
    Field("probability", L("Probability (basic events)", "الاحتمال (الأحداث الأساسية)"), "number", required=False, min=0, max=1, aliases=["p", "prob", "الاحتمالية"]),
], run_fta, min_rows=2, example_rows=[
    {"id": "TOP", "description": "Line stops unexpectedly", "parent": "", "gate": "OR"},
    {"id": "G1", "description": "Power loss", "parent": "TOP", "gate": "AND"},
    {"id": "E1", "description": "Grid failure", "parent": "G1", "probability": 0.02},
    {"id": "E2", "description": "Backup generator fails", "parent": "G1", "probability": 0.1},
    {"id": "G2", "description": "Hydraulic failure", "parent": "TOP", "gate": "OR"},
    {"id": "E3", "description": "Pump seal leak", "parent": "G2", "probability": 0.015},
    {"id": "E4", "description": "Oil overheats", "parent": "G2", "probability": 0.008},
    {"id": "E5", "description": "PLC software fault", "parent": "TOP", "probability": 0.004},
])


# --------------------------------------------------------------------------- event tree analysis

def run_eta(rows, params, ctx) -> Result:
    f0 = float(params["initiating_frequency"])
    barriers = rows
    if len(barriers) > 6:
        fail("too_many_barriers", "Up to 6 barriers are supported.", "يُدعم حتى 6 حواجز.")
    paths = []
    for outcome in itertools.product([True, False], repeat=len(barriers)):
        freq = f0
        seq = []
        for b, ok in zip(barriers, outcome):
            p = b["success_probability"]
            freq *= p if ok else (1 - p)
            seq.append((b["barrier"], ok))
        failed = [n for n, ok in seq if not ok]
        paths.append({"seq": seq, "freq": freq, "failed": failed})
    paths.sort(key=lambda p: -p["freq"])
    worst = next(p for p in paths if len(p["failed"]) == len(barriers))
    safe = [p for p in paths if not p["failed"]]
    res = Result()
    res.metric("initiating_frequency", L("Initiating event frequency (per year)", "تكرار الحدث البادئ (سنويًا)"), f0, digits=4)
    res.metric("barriers", L("Barriers", "الحواجز"), len(barriers))
    res.metric("paths", L("Outcome paths", "مسارات النتائج"), len(paths))
    res.metric("all_fail_frequency", L("All barriers fail (per year)", "فشل جميع الحواجز (سنويًا)"), worst["freq"], digits=6,
               display=f"{worst['freq']:.3e}")
    res.metric("safe_share", L("Fully controlled share", "نسبة السيطرة الكاملة"), safe[0]["freq"] / f0 * 100 if f0 else 0, "%", 2)
    res.table("paths", L("Outcome paths", "مسارات النتائج"), [
        ("path", L("Path", "المسار")), ("sequence", L("Barrier outcomes", "نتائج الحواجز")), ("failed", L("Barriers failed", "الحواجز الفاشلة")),
        ("frequency", L("Frequency per year", "التكرار سنويًا")), ("share", L("Share %", "النسبة %")),
    ], [{"path": i + 1, "sequence": L(" → ".join(f"{n}: {'OK' if ok else 'FAIL'}" for n, ok in p["seq"]), "؛ ".join(f"{n}: {'نجح' if ok else 'فشل'}" for n, ok in p["seq"])),
         "failed": len(p["failed"]), "frequency": p["freq"], "share": round(p["freq"] / f0 * 100, 4) if f0 else 0} for i, p in enumerate(paths)])

    def build(lang):
        labels = [F.tr(lang, f"Path {i + 1}", f"المسار {i + 1}") for i in range(len(paths))]
        colors = [F.DANGER if len(p["failed"]) == len(barriers) else F.AMBER if p["failed"] else F.ACCENT for p in paths]
        return F.figure([F.bar(labels, [p["freq"] for p in paths], F.tr(lang, "Frequency", "التكرار"), colors)],
                        F.layout(None, F.tr(lang, "Frequency per year (log)", "التكرار سنويًا (لوغاريتمي)"), height=340, legend=False, y_type="log"))

    res.chart("paths", L("Outcome frequencies", "تكرارات النتائج"), build)
    res.insight("critical", f"Worst case (all barriers fail): {num(worst['freq'], 3)} per year — about once every {fmt(1 / worst['freq'], 0) if worst['freq'] else '∞'} years.",
                f"أسوأ حالة (فشل جميع الحواجز): {num(worst['freq'], 3)} سنويًا، أي نحو مرة كل {fmt(1 / worst['freq'], 0) if worst['freq'] else '∞'} سنة.", key="worst")
    weakest = min(barriers, key=lambda b: b["success_probability"])
    res.insight("warning", f"Weakest barrier: {weakest['barrier']} (success {weakest['success_probability'] * 100:.1f}%). Improving it reduces every downstream failure path.",
                f"أضعف حاجز: {weakest['barrier']} (نسبة النجاح {weakest['success_probability'] * 100:.1f}%). تحسينه يقلل جميع مسارات الفشل التالية.", key="weakest")
    return res


ETA_SPEC = ToolSpec("eta", [
    Field("barrier", L("Barrier / safety function (in order)", "الحاجز / وظيفة الأمان (بالترتيب)"), "string", aliases=["safeguard", "layer", "function", "الحاجز", "الطبقة"]),
    Field("success_probability", L("Probability it works (0–1)", "احتمال نجاحه (0–1)"), "number", min=0, max=1, aliases=["success", "probability", "p", "احتمال النجاح"]),
], run_eta, params=[Field("initiating_frequency", L("Initiating event frequency (per year)", "تكرار الحدث البادئ (سنويًا)"), "number", min=0)],
    min_rows=1, example_params={"initiating_frequency": 0.5}, example_rows=[
        {"barrier": "Gas detector alarms", "success_probability": 0.95},
        {"barrier": "Automatic shut-off valve closes", "success_probability": 0.98},
        {"barrier": "Ventilation clears area", "success_probability": 0.9},
    ])
