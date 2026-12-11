"""Flowchart (4): turns an ordered list of process steps into a drawn flowchart and checks its logic.

Each row is one box: a start, a step, a yes/no decision or an end. Arrows follow the row order unless "then go to"
names another step; a decision's "if no, go to" draws the No branch. The engine reports hand-offs between people,
rework loops, unreachable steps and dead ends, which are the usual sources of delay and error in a process.
"""
from __future__ import annotations

import textwrap
from collections import defaultdict, deque

from . import figures as F
from .base import Field, L, Result, ToolSpec, ValidationFailed, err, fmt, join_names, opt

KINDS = {"start", "process", "decision", "end"}

# What the user prepares. Replaces the catalog's older guidance-only wording (see registry.py).
DATA_REQUIREMENTS = L(
    "The steps in the order they happen: what each one is, its type (start, step, yes/no decision, end), who does it, and where each decision's \"no\" answer leads. Times are optional.",
    "الخطوات بالترتيب الذي تحدث به: ما هي كل خطوة، ونوعها (بداية أو خطوة أو قرار نعم/لا أو نهاية)، ومن يقوم بها، وإلى أين تؤدي الإجابة \"لا\" في كل قرار. الأزمنة اختيارية.",
)


def _wrap(text: str, width: int = 24, lines: int = 3) -> str:
    parts = textwrap.wrap(text, width) or [text]
    if len(parts) > lines:
        parts = parts[:lines]
        parts[-1] = parts[-1][: width - 1] + "…"
    return "<br>".join(parts)


def run_flowchart(rows, params, ctx) -> Result:
    steps = []
    index: dict[str, int] = {}
    errors = []
    for r in rows:
        name = r["step"].strip()
        key = name.casefold()
        if key in index:
            errors.append(err("duplicate_step", f"\"{name}\" appears twice. Give every box a unique name (add a number if needed).",
                              f"\"{name}\" مكررة. أعطِ كل خطوة اسمًا مختلفًا (أضف رقمًا إن لزم).", row=r["_row"], column="step"))
            continue
        index[key] = len(steps)
        steps.append({"name": name, "kind": r.get("kind") or "process", "owner": (r.get("owner") or "").strip(),
                      "next": (r.get("next") or "").strip(), "no": (r.get("no_next") or "").strip(),
                      "time": r.get("duration"), "row": r["_row"]})
    if errors:
        raise ValidationFailed(errors)

    n = len(steps)
    edges: list[tuple[int, int, str]] = []  # (from, to, label: "" | "yes" | "no")
    for i, s in enumerate(steps):
        if s["kind"] == "end":
            if s["next"] or s["no"]:
                errors.append(err("end_has_next", f"\"{s['name']}\" is an end, so nothing can follow it. Clear \"then go to\" or change its type.",
                                  f"\"{s['name']}\" نهاية، فلا يمكن أن يليها شيء. امسح \"ثم انتقل إلى\" أو غيّر نوعها.", row=s["row"], column="next"))
            continue
        for field, label in (("next", "yes" if s["kind"] == "decision" else ""), ("no", "no")):
            target = s[field]
            if field == "no" and s["kind"] != "decision":
                if target:
                    errors.append(err("no_on_step", f"Only a decision can have an \"if no\" branch (row \"{s['name']}\").",
                                      f"فرع \"إذا كانت الإجابة لا\" للقرارات فقط (الصف \"{s['name']}\").", row=s["row"], column="no_next"))
                continue
            if not target:
                if field == "next" and i + 1 < n:
                    edges.append((i, i + 1, label))
                continue
            j = index.get(target.casefold())
            if j is None:
                errors.append(err("unknown_step", f"\"{target}\" is not the name of any step in the list.", f"\"{target}\" ليست اسم أي خطوة في القائمة.",
                                  row=s["row"], column=field if field == "next" else "no_next"))
            elif j == i:
                errors.append(err("self_loop", f"\"{s['name']}\" cannot lead to itself.", f"لا يمكن أن تؤدي \"{s['name']}\" إلى نفسها.", row=s["row"], column=field if field == "next" else "no_next"))
            else:
                edges.append((i, j, label))
    if errors:
        raise ValidationFailed(errors)

    out = defaultdict(list)
    incoming = defaultdict(int)
    for a, b, _ in edges:
        out[a].append(b)
        incoming[b] += 1
    # Reachability from the first box
    seen = {0}
    queue = deque([0])
    while queue:
        a = queue.popleft()
        for b in out[a]:
            if b not in seen:
                seen.add(b)
                queue.append(b)
    unreachable = [steps[i]["name"] for i in range(n) if i not in seen]
    dead_ends = [steps[i]["name"] for i in range(n) if steps[i]["kind"] != "end" and not out[i]]
    loops = [(a, b) for a, b, _ in edges if b < a]
    handoffs = [(a, b) for a, b, _ in edges if steps[a]["owner"] and steps[b]["owner"] and steps[a]["owner"].casefold() != steps[b]["owner"].casefold()]
    decisions = [s for s in steps if s["kind"] == "decision"]
    missing_no = [s["name"] for s in decisions if not s["no"]]
    owners = []
    for s in steps:
        if s["owner"] and s["owner"].casefold() not in {o.casefold() for o in owners}:
            owners.append(s["owner"])
    timed = [s for s in steps if isinstance(s["time"], (int, float))]

    res = Result()
    res.metric("steps", L("Boxes", "عدد المربعات"), n)
    res.metric("decisions", L("Decisions (yes/no)", "القرارات (نعم/لا)"), len(decisions))
    res.metric("handoffs", L("Hand-offs between people", "مرات انتقال العمل بين الأشخاص"), len(handoffs))
    res.metric("loops", L("Rework loops", "حلقات إعادة العمل"), len(loops))
    if timed:
        res.metric("time", L("Time of all timed steps (min)", "مجموع أزمنة الخطوات (دقيقة)"), sum(s["time"] for s in timed))

    kind_label = {"start": L("Start", "بداية"), "process": L("Step", "خطوة"), "decision": L("Decision", "قرار"), "end": L("End", "نهاية")}
    next_of = defaultdict(dict)
    for a, b, label in edges:
        next_of[a][label or "next"] = steps[b]["name"]
    res.table("steps", L("Process steps", "خطوات العملية"), [
        ("n", L("#", "#")), ("step", L("Step", "الخطوة")), ("kind", L("Type", "النوع")), ("owner", L("Who", "المسؤول")),
        ("then", L("Then (yes)", "ثم (نعم)")), ("if_no", L("If no", "إذا لا")), ("time", L("Time (min)", "الزمن (دقيقة)")),
    ], [{"n": i + 1, "step": s["name"], "kind": kind_label.get(s["kind"], kind_label["process"]), "owner": s["owner"],
         "then": next_of[i].get("yes") or next_of[i].get("next") or "", "if_no": next_of[i].get("no", ""),
         "time": s["time"] if isinstance(s["time"], (int, float)) else None} for i, s in enumerate(steps)])
    if handoffs:
        res.table("handoffs", L("Hand-offs", "نقاط انتقال العمل"), [
            ("from_step", L("From step", "من الخطوة")), ("from_owner", L("From", "من")), ("to_step", L("To step", "إلى الخطوة")), ("to_owner", L("To", "إلى")),
        ], [{"from_step": steps[a]["name"], "from_owner": steps[a]["owner"], "to_step": steps[b]["name"], "to_owner": steps[b]["owner"]} for a, b in handoffs])

    def box_text(s) -> str:
        text = _wrap(s["name"])
        if s["owner"]:
            text += f"<br><i>{F.short(s['owner'], 22)}</i>"
        return f"<b>{text}</b>" if s["kind"] in ("start", "end") else f"◆ {text}" if s["kind"] == "decision" else text

    texts = [box_text(s) for s in steps]
    # Estimated box size in px (11px font, 4px padding): arrows stop at the box edge instead of under it.
    half_h = [(t.count("<br>") + 1) * 7.5 + 7 for t in texts]
    half_w = [max(len(line) for line in t.replace("<b>", "").replace("</b>", "").replace("<i>", "").replace("</i>", "").split("<br>")) * 3.3 + 9
              for t in texts]

    def draw(lang: str):
        side = -1 if lang == "ar" else 1  # No branches run on the outer side; mirrored for right-to-left reading
        y = {i: -i * 1.0 for i in range(n)}
        anns, shapes = [], []
        lanes = {"no": 0, "jump": 0}
        for a, b, label in edges:
            if b == a + 1 and label != "no":
                arrow = F.arrow_annotation(0, y[a], 0, y[b])
                arrow.update({"startstandoff": half_h[a], "standoff": half_h[b] + 1})
                anns.append(arrow)
                if label == "yes":
                    anns.append({"x": 0, "y": (y[a] + y[b]) / 2, "xref": "x", "yref": "y", "showarrow": False, "xshift": 14 * side,
                                 "xanchor": "left" if side > 0 else "right", "text": F.tr(lang, "Yes", "نعم"),
                                 "font": {"size": 11, "color": F.ACCENT}})
                continue
            kind = "no" if label == "no" else "jump"
            lanes[kind] += 1
            direction = side if kind == "no" else -side
            x = direction * (1.45 + 0.38 * lanes[kind])
            back = b < a
            color = F.DANGER if back else (F.AMBER if kind == "no" else F.MUTED)
            for x0, y0, x1, y1 in ((0, y[a], x, y[a]), (x, y[a], x, y[b])):
                shapes.append({"type": "line", "xref": "x", "yref": "y", "x0": x0, "y0": y0, "x1": x1, "y1": y1,
                               "line": {"color": color, "width": 1.4, "dash": "dot" if back else "solid"}})
            arrow = F.arrow_annotation(x, y[b], 0, y[b], color=color)
            arrow["standoff"] = half_w[b] + 1
            anns.append(arrow)
            if label:
                anns.append({"x": x, "y": y[a], "xref": "x", "yref": "y", "showarrow": False, "yshift": 10,
                             "text": F.tr(lang, "No", "لا") if label == "no" else F.tr(lang, "Yes", "نعم"),
                             "font": {"size": 11, "color": F.DANGER if label == "no" else F.ACCENT}})
        for i, s in enumerate(steps):
            if s["kind"] in ("start", "end"):
                anns.append(F.node_annotation(0, y[i], texts[i], border=F.ACCENT, bg="#E3F1EA"))
            elif s["kind"] == "decision":
                anns.append(F.node_annotation(0, y[i], texts[i], border=F.AMBER, bg="#FDF3E6"))
            else:
                anns.append(F.node_annotation(0, y[i], texts[i], border="#8A9690", bg="#FFFFFF"))
        reach = 1.45 + 0.38 * max(lanes["no"], lanes["jump"], 1) + 0.55
        lay = F.blank_layout(height=max(320, 86 * n + 40), x_range=[-reach, reach], y_range=[-(n - 1) - 0.6, 0.6])
        lay["annotations"] = anns
        lay["shapes"] = shapes
        return F.figure([{"type": "scatter", "mode": "markers", "x": [0] * n, "y": [y[i] for i in range(n)],
                          "marker": {"size": 1, "color": "#FFFFFF"}, "hoverinfo": "skip", "name": ""}], lay)

    res.chart("flowchart", L("Flowchart", "المخطط الانسيابي"), draw)
    if owners and len(owners) > 1:
        per_owner = defaultdict(int)
        for s in steps:
            if s["owner"]:
                per_owner[s["owner"].casefold()] += 1
        res.chart("owners", L("Boxes per person or team", "عدد المربعات لكل شخص أو فريق"), lambda lang: F.figure(
            [F.bar(owners, [per_owner[o.casefold()] for o in owners], F.tr(lang, "Boxes", "المربعات"), F.ACCENT)],
            F.layout(None, F.tr(lang, "Boxes", "المربعات"), height=300, legend=False)))

    # Findings, most important first
    if unreachable:
        res.insight("critical", f"{len(unreachable)} step(s) can never be reached from the start ({join_names(unreachable[:4], 'en')}). Link them or remove them.",
                    f"خطوات لا يمكن الوصول إليها من البداية (العدد: {len(unreachable)}): {join_names(unreachable[:4], 'ar')}. اربطها أو احذفها.", key="unreachable")
    if dead_ends:
        res.insight("critical", f"The process stops without an end at: {join_names(dead_ends[:4], 'en')}. Say what happens next or mark it as an end.",
                    f"تتوقف العملية دون نهاية عند: {join_names(dead_ends[:4], 'ar')}. حدّد ما يحدث بعدها أو اجعلها نهاية.", key="dead_ends")
    if loops:
        names = [f"{steps[a]['name']} → {steps[b]['name']}" for a, b in loops[:3]]
        res.insight("warning", f"{len(loops)} rework loop(s): work goes back ({'; '.join(names)}). Each loop is time and effort spent twice; find out how often it happens and why.",
                    f"عدد حلقات إعادة العمل: {len(loops)}، يعود فيها العمل إلى الخلف ({'؛ '.join(names)}). كل حلقة تعني وقتًا وجهدًا مضاعفًا؛ اعرف كم مرة تتكرر ولماذا.", key="loops")
    if handoffs:
        res.insight("warning", f"Work changes hands {len(handoffs)} time(s) between {len(owners)} people or teams. Hand-offs are where work waits and information gets lost; check whether some can be removed.",
                    f"عدد مرات انتقال العمل من جهة إلى أخرى: {len(handoffs)} (عدد الجهات المشاركة: {len(owners)}). نقاط الانتقال هي حيث ينتظر العمل وتضيع المعلومات؛ تحقّق مما إذا كان يمكن إلغاء بعضها.", key="handoffs")
    if missing_no:
        res.insight("warning", f"Decision(s) without a \"No\" branch: {join_names(missing_no[:4], 'en')}. Show what happens when the answer is no.",
                    f"قرارات بلا فرع \"لا\": {join_names(missing_no[:4], 'ar')}. وضّح ما يحدث عندما تكون الإجابة لا.", key="missing_no")
    if steps[0]["kind"] != "start":
        res.insight("info", "The first box is not marked as the start. Mark where the process begins so everyone agrees on its scope.",
                    "المربع الأول ليس محددًا كبداية. حدّد أين تبدأ العملية ليتفق الجميع على نطاقها.", key="no_start")
    if not any(s["kind"] == "end" for s in steps):
        res.insight("info", "No box is marked as an end. Mark where the process finishes.", "لا يوجد مربع محدد كنهاية. حدّد أين تنتهي العملية.", key="no_end")
    if timed:
        longest = max(timed, key=lambda s: s["time"])
        res.insight("info", f"The longest step is \"{longest['name']}\" ({fmt(longest['time'])} min) — a first place to look for delay.",
                    f"أطول خطوة هي \"{longest['name']}\" ({fmt(longest['time'])} دقيقة)، وهي أول مكان يُبحث فيه عن التأخير.", key="longest")
    if not (unreachable or dead_ends or loops or handoffs or missing_no):
        res.insight("positive", "The flow is complete: every step is reachable and every path ends.", "التدفق مكتمل: كل خطوة يمكن الوصول إليها وكل مسار له نهاية.", key="clean")
    return res


SPEC = ToolSpec("flowchart", [
    Field("step", L("Step or question", "الخطوة أو السؤال"), "string",
          aliases=["activity", "task", "action", "box", "name", "description", "النشاط", "المهمة", "الإجراء", "الخطوة", "الوصف"],
          help=L("What happens, in a few words. For a decision, write it as a yes/no question.", "ما الذي يحدث، بكلمات قليلة. للقرار اكتبه كسؤال إجابته نعم أو لا.")),
    Field("kind", L("Type", "النوع"), "select", required=False, default="process", options=[
        opt("start", "Start", "بداية", "begin", "trigger", "ابدأ", "البداية", "بدء"),
        opt("process", "Step", "خطوة", "task", "activity", "action", "process", "عملية", "نشاط", "مهمة"),
        opt("decision", "Decision (yes/no question)", "قرار (سؤال نعم/لا)", "decision", "question", "check", "if", "قرار", "سؤال", "فحص", "هل"),
        opt("end", "End", "نهاية", "finish", "stop", "done", "النهاية", "انتهاء", "إنهاء")],
          aliases=["shape", "type", "symbol", "الشكل", "النوع"],
          help=L("Start, Step, Decision or End. Blank means Step.", "بداية أو خطوة أو قرار أو نهاية. الفارغ يعني خطوة.")),
    Field("owner", L("Who does it", "من يقوم بها"), "string", required=False,
          aliases=["role", "department", "responsible", "team", "actor", "swimlane", "الدور", "القسم", "المسؤول", "الفريق", "الجهة"]),
    Field("next", L("Then go to", "ثم انتقل إلى"), "string", required=False,
          aliases=["next step", "goes to", "yes", "if yes", "الخطوة التالية", "التالي", "نعم", "إذا نعم"],
          help=L("Leave blank to continue to the next row. For a decision, this is where \"yes\" goes.", "اتركه فارغًا للانتقال إلى الصف التالي. في القرار هو مسار الإجابة \"نعم\".")),
    Field("no_next", L("If no, go to", "إذا كانت الإجابة لا، انتقل إلى"), "string", required=False,
          aliases=["no", "if no", "else", "otherwise", "لا", "إذا لا", "وإلا"],
          help=L("Decisions only: the step the \"no\" answer leads to.", "للقرارات فقط: الخطوة التي تؤدي إليها الإجابة \"لا\".")),
    Field("duration", L("Time (min)", "الزمن (دقيقة)"), "number", required=False, min=0,
          aliases=["time", "minutes", "duration", "min", "الوقت", "المدة", "دقائق"]),
], run_flowchart, min_rows=3, engine_kind="worksheet", example_rows=[
    {"step": "Material arrives at receiving", "kind": "Start", "owner": "Warehouse", "duration": 5},
    {"step": "Check delivery note against PO", "kind": "Step", "owner": "Warehouse", "duration": 10},
    {"step": "Documents complete?", "kind": "Decision (yes/no question)", "owner": "Warehouse", "next": "Take a sample", "no_next": "Ask supplier for missing documents"},
    {"step": "Ask supplier for missing documents", "kind": "Step", "owner": "Procurement", "next": "Check delivery note against PO", "duration": 60},
    {"step": "Take a sample", "kind": "Step", "owner": "Quality", "duration": 15},
    {"step": "Sample within specification?", "kind": "Decision (yes/no question)", "owner": "Quality", "next": "Release lot to stock", "no_next": "Quarantine lot and raise NCR"},
    {"step": "Quarantine lot and raise NCR", "kind": "Step", "owner": "Quality", "next": "Lot closed", "duration": 20},
    {"step": "Release lot to stock", "kind": "Step", "owner": "Warehouse", "duration": 10},
    {"step": "Lot closed", "kind": "End"},
])
