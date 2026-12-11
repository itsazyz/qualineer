"""Lean tools: VSM (46), spaghetti (54), SMED (49), TPM metrics (53), 5S (45), kanban sizing (48), kaizen/gemba (52)."""
from __future__ import annotations

import math
from collections import OrderedDict, defaultdict

from . import figures as F
from .base import YES_NO, Field, L, Result, ToolSpec, ValidationFailed, err, fail, fmt, join_names, opt, pct


# --------------------------------------------------------------------------- value stream map

def run_vsm(rows, params, ctx) -> Result:
    avail_min = float(params["available_minutes"])
    shifts = float(params.get("shifts_per_day") or 1)
    demand = float(params["daily_demand"])
    if avail_min <= 0 or demand <= 0:
        fail("bad_params", "Available time and customer demand must be greater than zero.", "يجب أن يكون الوقت المتاح وطلب العميل أكبر من صفر.", column="daily_demand")
    avail_s_day = avail_min * 60 * shifts
    takt = avail_s_day / demand
    steps = []
    for r in rows:
        uptime = (r.get("uptime_pct") if r.get("uptime_pct") is not None else 100) / 100
        if uptime <= 0:
            raise ValidationFailed([err("uptime_zero", "Uptime must be above 0%.", "يجب أن تكون نسبة التشغيل أعلى من 0%.", row=r["_row"], column="uptime_pct")])
        ct = r["cycle_time_s"]
        ops = r.get("operators") or 1
        eff = ct / uptime
        steps.append({**r, "effective_ct": eff, "va": (r.get("value_added") or "yes") == "yes", "wip": r.get("wip_units") or 0,
                      "wait_days": (r.get("wip_units") or 0) / demand, "ops": ops})
    total_ct = sum(s["cycle_time_s"] for s in steps)
    va_time = sum(s["cycle_time_s"] for s in steps if s["va"])
    wait_days = sum(s["wait_days"] for s in steps)
    lead_s = wait_days * avail_s_day + total_ct
    pce = va_time / lead_s * 100 if lead_s else 0
    bottleneck = max(steps, key=lambda s: s["effective_ct"])
    over = [s for s in steps if s["effective_ct"] > takt]
    total_wip = sum(s["wip"] for s in steps)
    res = Result()
    res.metric("takt_time_s", L("Takt time", "زمن التكت"), takt, "s", 1)
    res.metric("lead_time_days", L("Production lead time", "زمن التدفق الكلي"), lead_s / avail_s_day, L("days", "يوم")["en"], 2,
               display=L(f"{fmt(lead_s / avail_s_day)} days", f"{fmt(lead_s / avail_s_day)} يوم"))
    res.metric("value_added_s", L("Value-added time", "زمن القيمة المضافة"), va_time, "s", 1)
    res.metric("pce_pct", L("Process cycle efficiency", "كفاءة دورة العملية"), pce, "%", 2, display=pct(pce, 2))
    res.metric("bottleneck", L("Bottleneck step", "خطوة الاختناق"), bottleneck["step"], display=bottleneck["step"])
    res.metric("bottleneck_ct_s", L("Bottleneck effective cycle time", "زمن الدورة الفعلي لخطوة الاختناق"), bottleneck["effective_ct"], "s", 1)
    res.metric("total_wip", L("Total inventory (WIP)", "إجمالي المخزون تحت التشغيل"), total_wip)
    res.metric("operators", L("Operators", "العاملون"), sum(s["ops"] for s in steps))
    res.table("steps", L("Process steps", "خطوات العملية"), [
        ("step", L("Step", "الخطوة")), ("cycle_time_s", L("Cycle time (s)", "زمن الدورة (ث)")), ("uptime_pct", L("Uptime %", "نسبة التشغيل %")),
        ("effective_ct", L("Effective CT (s)", "زمن الدورة الفعلي (ث)")), ("changeover_min", L("Changeover (min)", "زمن التبديل (د)")),
        ("wip", L("Inventory before step", "المخزون قبل الخطوة")), ("wait_days", L("Waiting (days)", "الانتظار (يوم)")),
        ("vs_takt", L("vs. takt", "مقارنة بالتكت")),
    ], [{"step": s["step"], "cycle_time_s": s["cycle_time_s"], "uptime_pct": s.get("uptime_pct") if s.get("uptime_pct") is not None else 100,
         "effective_ct": round(s["effective_ct"], 2), "changeover_min": s.get("changeover_min"), "wip": s["wip"], "wait_days": round(s["wait_days"], 3),
         "vs_takt": L("Above takt", "أعلى من التكت") if s["effective_ct"] > takt else L("OK", "ضمن التكت")} for s in steps])
    names = [s["step"] for s in steps]

    def balance(lang):
        colors = [F.DANGER if s["effective_ct"] > takt else F.ACCENT for s in steps]
        lay = F.layout(None, F.tr(lang, "Seconds", "ثوانٍ"), height=340, legend=False)
        return F.figure([F.bar(names, [round(s["effective_ct"], 2) for s in steps], F.tr(lang, "Effective cycle time", "زمن الدورة الفعلي"), colors)],
                        F.with_lines(lay, F.hline(takt, F.AMBER, F.tr(lang, f"Takt {takt:.0f} s", f"التكت {takt:.0f} ث"))))

    def timeline(lang):
        wait_h = [round(s["wait_days"] * avail_s_day / 3600, 3) for s in steps]
        proc_h = [round(s["cycle_time_s"] / 3600, 5) for s in steps]
        data = [F.bar(names, wait_h, F.tr(lang, "Waiting (inventory)", "الانتظار (المخزون)"), F.NEUTRAL),
                F.bar(names, proc_h, F.tr(lang, "Processing", "المعالجة"), F.ACCENT)]
        return F.figure(data, F.layout(None, F.tr(lang, "Working hours", "ساعات العمل"), height=320, barmode="stack"))

    res.chart("balance", L("Cycle time vs. takt", "زمن الدورة مقابل التكت"), balance)
    res.chart("timeline", L("Lead-time ladder", "سلّم زمن التدفق"), timeline)
    res.insight("critical" if over else "positive",
                f"{len(over)} step(s) run slower than takt ({takt:.0f} s): {join_names([s['step'] for s in over], 'en')}." if over else f"All steps meet takt ({takt:.0f} s).",
                f"{len(over)} خطوة أبطأ من زمن التكت ({takt:.0f} ث): {join_names([s['step'] for s in over], 'ar')}." if over else f"جميع الخطوات ضمن زمن التكت ({takt:.0f} ث).", key="takt")
    res.insight("info", f"Bottleneck: {bottleneck['step']} at {bottleneck['effective_ct']:.0f} s effective cycle time.",
                f"الاختناق: {bottleneck['step']} بزمن دورة فعلي {bottleneck['effective_ct']:.0f} ث.", key="bottleneck")
    res.insight("warning" if pce < 5 else "info",
                f"Only {pce:.2f}% of the lead time adds value; the rest is waiting in {fmt(total_wip)} units of inventory.",
                f"تضيف {pce:.2f}% فقط من زمن التدفق قيمة، والباقي انتظار في مخزون قدره {fmt(total_wip)} وحدة.", key="pce")
    biggest = max(steps, key=lambda s: s["wait_days"])
    if biggest["wait_days"] > 0:
        res.insight("info", f"Largest queue is before {biggest['step']} ({biggest['wait_days']:.1f} days of demand).",
                    f"أكبر طابور قبل خطوة {biggest['step']} ({biggest['wait_days']:.1f} يوم من الطلب).", key="queue")
    return res


VSM_SPEC = ToolSpec("vsm", [
    Field("step", L("Process step", "خطوة العملية"), "string", aliases=["process", "operation", "station", "الخطوة", "العملية", "المحطة"]),
    Field("cycle_time_s", L("Cycle time (seconds)", "زمن الدورة (ثوانٍ)"), "number", min=0.001, aliases=["cycle time", "ct", "c/t", "زمن الدورة"]),
    Field("changeover_min", L("Changeover (minutes)", "زمن التبديل (دقائق)"), "number", required=False, min=0, aliases=["changeover", "c/o", "setup", "التبديل", "التجهيز"]),
    Field("uptime_pct", L("Uptime %", "نسبة التشغيل %"), "number", required=False, min=1, max=100, aliases=["uptime", "availability", "الإتاحة"]),
    Field("operators", L("Operators", "العاملون"), "number", required=False, min=0, aliases=["people", "staff", "العمال"]),
    Field("wip_units", L("Inventory before step (units)", "المخزون قبل الخطوة (وحدات)"), "number", required=False, min=0, aliases=["inventory", "wip", "queue", "المخزون"]),
    Field("value_added", L("Value-adding step?", "هل تضيف قيمة؟"), "select", required=False, options=YES_NO, default="yes", aliases=["va", "value added"]),
], run_vsm, params=[
    Field("available_minutes", L("Available minutes per shift", "الدقائق المتاحة لكل وردية"), "number", min=1),
    Field("shifts_per_day", L("Shifts per day", "عدد الورديات يوميًا"), "number", required=False, min=1, max=4, default=1),
    Field("daily_demand", L("Customer demand per day (units)", "طلب العميل اليومي (وحدات)"), "number", min=0.001),
], min_rows=1, example_params={"available_minutes": 450, "shifts_per_day": 2, "daily_demand": 920}, example_rows=[
    {"step": "Stamping", "cycle_time_s": 1, "changeover_min": 60, "uptime_pct": 85, "operators": 1, "wip_units": 4600, "value_added": "yes"},
    {"step": "Welding I", "cycle_time_s": 39, "changeover_min": 10, "uptime_pct": 100, "operators": 1, "wip_units": 1100, "value_added": "yes"},
    {"step": "Welding II", "cycle_time_s": 46, "changeover_min": 10, "uptime_pct": 80, "operators": 1, "wip_units": 1600, "value_added": "yes"},
    {"step": "Assembly I", "cycle_time_s": 62, "changeover_min": 0, "uptime_pct": 100, "operators": 1, "wip_units": 1200, "value_added": "yes"},
    {"step": "Assembly II", "cycle_time_s": 40, "changeover_min": 0, "uptime_pct": 100, "operators": 1, "wip_units": 2700, "value_added": "yes"},
    {"step": "Shipping", "cycle_time_s": 10, "operators": 1, "wip_units": 1440, "value_added": "no"},
])


# --------------------------------------------------------------------------- spaghetti diagram

def run_spaghetti(rows, params, ctx) -> Result:
    trips = float(params.get("trips_per_day") or 1)
    speed = float(params.get("walk_speed_m_s") or 1.2)
    metric = params.get("path_metric") or "straight"
    pts = sorted(rows, key=lambda r: (r.get("seq") if r.get("seq") is not None else r["_row"], r["_row"]))
    if len(pts) < 2:
        fail("too_few_points", "At least 2 stops are needed to draw a path.", "يلزم موقفان على الأقل لرسم المسار.")
    legs = []
    visited: dict[str, int] = {}
    backtracks = 0
    for i, p in enumerate(pts):
        key = p["location"].strip().casefold()
        if key in visited and i > 0 and visited[key] < i - 1:
            backtracks += 1
        visited.setdefault(key, i)
        if i == 0:
            continue
        a = pts[i - 1]
        dx, dy = p["x"] - a["x"], p["y"] - a["y"]
        d = abs(dx) + abs(dy) if metric == "aisle" else math.hypot(dx, dy)
        legs.append({"leg": i, "from": a["location"], "to": p["location"], "distance": d})
    total = sum(l["distance"] for l in legs)
    if total <= 0:
        fail("zero_distance", "All stops are at the same position — check the coordinates.", "جميع المواقف في الموضع نفسه؛ تحقّق من الإحداثيات.", column="x")
    unique = len({p["location"].strip().casefold() for p in pts})
    res = Result()
    res.metric("stops", L("Stops", "المواقف"), len(pts))
    res.metric("locations", L("Distinct locations", "المواقع المختلفة"), unique)
    res.metric("distance_per_cycle_m", L("Distance per cycle", "المسافة لكل دورة"), total, "m", 1)
    res.metric("distance_per_day_m", L("Distance per day", "المسافة يوميًا"), total * trips, "m", 0)
    res.metric("distance_per_day_km", L("Distance per day (km)", "المسافة يوميًا (كم)"), total * trips / 1000, "km", 2)
    res.metric("walking_min_per_day", L("Walking time per day", "زمن المشي يوميًا"), total * trips / speed / 60, "min", 1)
    res.metric("backtracks", L("Returns to an earlier location", "العودة إلى موقع سابق"), backtracks)
    longest = max(legs, key=lambda l: l["distance"])
    res.metric("longest_leg_m", L("Longest single move", "أطول حركة منفردة"), longest["distance"], "m", 1)
    res.table("legs", L("Moves", "الحركات"), [
        ("leg", L("Move", "الحركة")), ("from", L("From", "من")), ("to", L("To", "إلى")), ("distance", L("Distance (m)", "المسافة (م)")), ("share", L("Share %", "النسبة %")),
    ], [{**l, "distance": round(l["distance"], 2), "share": round(l["distance"] / total * 100, 1)} for l in legs])
    loc_counts = OrderedDict()
    for p in pts:
        loc_counts[p["location"]] = loc_counts.get(p["location"], 0) + 1

    def path(lang):
        xs, ys = [p["x"] for p in pts], [p["y"] for p in pts]
        anns = []
        for i in range(1, len(pts)):
            anns.append(F.arrow_annotation(xs[i - 1], ys[i - 1], xs[i], ys[i], color=F.AMBER))
        seen = set()
        for p in pts:
            k = p["location"].strip().casefold()
            if k in seen:
                continue
            seen.add(k)
            anns.append({"x": p["x"], "y": p["y"], "xref": "x", "yref": "y", "text": F.short(p["location"], 18), "showarrow": False, "yshift": 14,
                         "font": {"size": 11, "color": F.INK}})
        lay = F.layout(F.tr(lang, "x (m)", "س (م)"), F.tr(lang, "y (m)", "ص (م)"), height=440, legend=False)
        lay["annotations"] = anns
        lay["yaxis"]["scaleanchor"] = "x"
        return F.figure([F.line(xs, ys, F.tr(lang, "Path", "المسار"), F.AMBER, width=1.5, marker_color=F.ACCENT, marker_size=10)], lay)

    def legs_chart(lang):
        return F.figure([F.bar([f"{l['leg']}. {F.short(l['from'], 12)}→{F.short(l['to'], 12)}" for l in legs], [round(l["distance"], 2) for l in legs],
                               F.tr(lang, "Distance", "المسافة"), [F.DANGER if l is longest else F.ACCENT for l in legs])],
                        F.layout(None, F.tr(lang, "Metres", "أمتار"), height=320, legend=False, x_tickangle=-30))

    res.chart("path", L("Spaghetti diagram", "مخطط السباغيتي"), path)
    res.chart("legs", L("Distance per move", "المسافة لكل حركة"), legs_chart)
    res.insight("critical" if total * trips > 3000 else "info",
                f"The route covers {total:.0f} m per cycle — {total * trips / 1000:.2f} km and about {total * trips / speed / 60:.0f} minutes of walking per day.",
                f"يغطي المسار {total:.0f} م لكل دورة، أي {total * trips / 1000:.2f} كم ونحو {total * trips / speed / 60:.0f} دقيقة مشي يوميًا.", key="distance")
    res.insight("warning" if longest["distance"] / total > 0.25 else "info",
                f"Longest move: {longest['from']} → {longest['to']} ({longest['distance']:.0f} m, {longest['distance'] / total * 100:.0f}% of the route). Moving these two closer gives the biggest saving.",
                f"أطول حركة: من {longest['from']} إلى {longest['to']} ({longest['distance']:.0f} م، {longest['distance'] / total * 100:.0f}% من المسار). تقريب هذين الموقعين يحقق أكبر توفير.", key="longest")
    if backtracks:
        res.insight("warning", f"The operator returns to an earlier location {backtracks} time(s) — a sign of poor layout or sequence.",
                    f"يعود العامل إلى موقع سابق {backtracks} مرة، وهذا مؤشر على سوء التخطيط أو التسلسل.", key="backtracks")
    busiest = max(loc_counts.items(), key=lambda kv: kv[1])
    if busiest[1] > 1:
        res.insight("info", f"Most visited: {busiest[0]} ({busiest[1]} visits) — place it centrally.", f"الأكثر زيارة: {busiest[0]} ({busiest[1]} زيارات)؛ ضعه في موقع مركزي.", key="busiest")
    return res


SPAGHETTI_SPEC = ToolSpec("spaghetti-diagram", [
    Field("seq", L("Order (optional)", "الترتيب (اختياري)"), "integer", required=False, min=0, aliases=["order", "step", "sequence", "#", "الترتيب", "التسلسل"]),
    Field("location", L("Location", "الموقع"), "string", aliases=["stop", "station", "place", "area", "المحطة", "المكان", "المنطقة"]),
    Field("x", L("X position (m)", "الموضع س (م)"), "number", aliases=["x (m)", "x_m", "س"]),
    Field("y", L("Y position (m)", "الموضع ص (م)"), "number", aliases=["y (m)", "y_m", "ص"]),
], run_spaghetti, params=[
    Field("trips_per_day", L("Cycles per day", "الدورات يوميًا"), "number", required=False, min=1, default=1),
    Field("walk_speed_m_s", L("Walking speed (m/s)", "سرعة المشي (م/ث)"), "number", required=False, min=0.3, max=3, default=1.2),
    Field("path_metric", L("Distance measure", "طريقة قياس المسافة"), "select", required=False, default="straight", options=[
        opt("straight", "Straight line", "خط مستقيم"), opt("aisle", "Along aisles (right angles)", "عبر الممرات (زوايا قائمة)")]),
], min_rows=2, example_params={"trips_per_day": 40, "walk_speed_m_s": 1.2, "path_metric": "aisle"}, example_rows=[
    {"seq": 1, "location": "Workbench", "x": 2, "y": 2}, {"seq": 2, "location": "Parts rack", "x": 14, "y": 3},
    {"seq": 3, "location": "Workbench", "x": 2, "y": 2}, {"seq": 4, "location": "Tool crib", "x": 6, "y": 12},
    {"seq": 5, "location": "Press", "x": 18, "y": 10}, {"seq": 6, "location": "Inspection", "x": 10, "y": 16},
    {"seq": 7, "location": "Parts rack", "x": 14, "y": 3}, {"seq": 8, "location": "Workbench", "x": 2, "y": 2},
])


# --------------------------------------------------------------------------- SMED

def run_smed(rows, params, ctx) -> Result:
    cur_int = sum(r["duration_min"] for r in rows if r["type"] == "internal")
    cur_ext = sum(r["duration_min"] for r in rows if r["type"] == "external")
    if cur_int <= 0:
        fail("no_internal", "No internal (machine-stopped) time was entered, so there is no changeover to reduce.",
             "لم يُدخل أي زمن داخلي (أثناء توقف الآلة)، فلا يوجد زمن تبديل لتقليله.", column="type")
    out = []
    new_int = 0.0
    for r in rows:
        red = (r.get("reduction_pct") or 0) / 100
        convert = r["type"] == "internal" and (r.get("convert") or "no") == "yes"
        new_d = r["duration_min"] * (1 - red)
        new_type = "external" if convert else r["type"]
        if new_type == "internal":
            new_int += new_d
        out.append({"activity": r["activity"], "type": r["type"], "duration": r["duration_min"], "new_type": new_type, "new_duration": round(new_d, 2)})
    saving = cur_int - new_int
    per_year = (params.get("changeovers_per_week") or 0) * 50 * saving / 60
    res = Result()
    res.metric("current_changeover_min", L("Current changeover (machine stopped)", "زمن التبديل الحالي (الآلة متوقفة)"), cur_int, "min", 1)
    res.metric("proposed_changeover_min", L("Proposed changeover", "زمن التبديل المقترح"), new_int, "min", 1)
    res.metric("reduction_pct", L("Reduction", "نسبة التخفيض"), saving / cur_int * 100, "%", 1, display=pct(saving / cur_int * 100))
    res.metric("external_min", L("Work done while running (current)", "أعمال أثناء التشغيل (الحالي)"), cur_ext, "min", 1)
    if per_year:
        res.metric("hours_saved_per_year", L("Machine hours freed per year", "ساعات تشغيل محررة سنويًا"), per_year, "h", 0)
    TYPE = {"internal": L("Internal", "داخلي"), "external": L("External", "خارجي")}
    res.table("activities", L("Changeover activities", "أنشطة التبديل"), [
        ("activity", L("Activity", "النشاط")), ("type", L("Now", "الآن")), ("duration", L("Minutes now", "الدقائق الآن")),
        ("new_type", L("Proposed", "المقترح")), ("new_duration", L("Minutes proposed", "الدقائق المقترحة")),
    ], [{**o, "type": TYPE[o["type"]], "new_type": TYPE[o["new_type"]]} for o in out])

    def build(lang):
        labels = [F.tr(lang, "Current", "الحالي"), F.tr(lang, "Proposed", "المقترح")]
        cur_e = cur_ext
        new_e = sum(o["new_duration"] for o in out if o["new_type"] == "external")
        return F.figure([F.bar(labels, [cur_int, round(new_int, 2)], F.tr(lang, "Internal (machine stopped)", "داخلي (الآلة متوقفة)"), F.DANGER),
                         F.bar(labels, [cur_e, round(new_e, 2)], F.tr(lang, "External (machine running)", "خارجي (الآلة تعمل)"), F.ACCENT_SOFT)],
                        F.layout(None, F.tr(lang, "Minutes", "دقائق"), height=320, barmode="stack"))

    res.chart("changeover", L("Changeover before and after", "التبديل قبل وبعد"), build)
    res.insight("positive" if saving > 0 else "info", f"Changeover drops from {cur_int:.0f} to {new_int:.0f} minutes ({saving / cur_int * 100:.0f}% less machine downtime).",
                f"ينخفض زمن التبديل من {cur_int:.0f} إلى {new_int:.0f} دقيقة (توقف أقل للآلة بنسبة {saving / cur_int * 100:.0f}%).", key="saving")
    candidates = [r for r in rows if r["type"] == "internal" and (r.get("convert") or "no") == "no"]
    if candidates:
        big = max(candidates, key=lambda r: r["duration_min"])
        res.insight("info", f"Largest remaining internal step: \"{big['activity']}\" ({big['duration_min']:g} min). Ask whether it can be prepared while the machine runs.",
                    f"أكبر خطوة داخلية متبقية: \"{big['activity']}\" ({big['duration_min']:g} دقيقة). اسأل: هل يمكن تجهيزها أثناء تشغيل الآلة؟", key="next")
    if new_int > 10:
        res.insight("info", "Single-minute exchange of die means under 10 minutes; keep iterating.", "يعني التبديل في دقائق معدودة أقل من 10 دقائق؛ واصل التحسين.", key="target")
    return res


SMED_SPEC = ToolSpec("smed", [
    Field("activity", L("Activity", "النشاط"), "string", aliases=["task", "step", "element", "المهمة", "الخطوة"]),
    Field("duration_min", L("Duration (minutes)", "المدة (دقائق)"), "number", min=0, aliases=["duration", "minutes", "time", "المدة", "الدقائق"]),
    Field("type", L("Internal or external", "داخلي أم خارجي"), "select", options=[
        opt("internal", "Internal (machine stopped)", "داخلي (الآلة متوقفة)", "i", "in", "داخلي"),
        opt("external", "External (machine running)", "خارجي (الآلة تعمل)", "e", "ex", "out", "خارجي")]),
    Field("convert", L("Can become external?", "هل يمكن تحويله إلى خارجي؟"), "select", required=False, options=YES_NO, default="no"),
    Field("reduction_pct", L("Planned time reduction %", "التخفيض المخطط للزمن %"), "number", required=False, min=0, max=100, default=0),
], run_smed, params=[Field("changeovers_per_week", L("Changeovers per week", "عدد التبديلات أسبوعيًا"), "number", required=False, min=0)],
    min_rows=1, example_params={"changeovers_per_week": 10}, example_rows=[
        {"activity": "Fetch next die from store", "duration_min": 12, "type": "internal", "convert": "yes", "reduction_pct": 0},
        {"activity": "Unclamp and remove die", "duration_min": 8, "type": "internal", "convert": "no", "reduction_pct": 50},
        {"activity": "Clean bolster", "duration_min": 5, "type": "internal", "convert": "no", "reduction_pct": 20},
        {"activity": "Position and clamp new die", "duration_min": 15, "type": "internal", "convert": "no", "reduction_pct": 60},
        {"activity": "Trial parts and adjust", "duration_min": 20, "type": "internal", "convert": "no", "reduction_pct": 50},
        {"activity": "Prepare paperwork", "duration_min": 6, "type": "external", "convert": "no", "reduction_pct": 0},
    ])


# --------------------------------------------------------------------------- TPM metrics (OEE)

def run_tpm(rows, params, ctx) -> Result:
    out = []
    errors = []
    for r in rows:
        planned, down = r["planned_time_min"], r.get("downtime_min") or 0
        if down > planned:
            errors.append(err("downtime_gt_planned", "Downtime cannot exceed planned time.", "لا يمكن أن يتجاوز زمن التوقف الزمن المخطط.", row=r["_row"], column="downtime_min"))
            continue
        if r["good_count"] > r["total_count"]:
            errors.append(err("good_gt_total", "Good units cannot exceed total units.", "لا يمكن أن تتجاوز الوحدات السليمة إجمالي الوحدات.", row=r["_row"], column="good_count"))
            continue
        run_s = (planned - down) * 60
        if run_s <= 0 or r["total_count"] <= 0:
            errors.append(err("no_run", "There was no run time or no output on this row.", "لا يوجد زمن تشغيل أو إنتاج في هذا الصف.", row=r["_row"]))
            continue
        A = run_s / (planned * 60)
        P = r["ideal_cycle_time_s"] * r["total_count"] / run_s
        if P > 1.05:
            errors.append(err("performance_gt_100", f"Performance would be {P * 100:.0f}% — the ideal cycle time looks too long for this output.",
                              f"سيكون الأداء {P * 100:.0f}%؛ يبدو زمن الدورة المثالي طويلًا جدًا مقارنة بالإنتاج.", row=r["_row"], column="ideal_cycle_time_s"))
            continue
        Q = r["good_count"] / r["total_count"]
        failures = r.get("failures") or 0
        run_min = run_s / 60
        net_min = run_min * min(P, 1.0)  # time the output would take at the ideal rate (performance capped at 100%)
        repair = (r.get("repair_time_min") or down) if failures else 0.0
        out.append({"machine": r["machine"], "A": A, "P": min(P, 1.0), "Q": Q, "OEE": A * min(P, 1.0) * Q,
                    "mtbf": run_min / failures if failures else None, "mttr": repair / failures if failures else None,
                    "planned": planned, "run": run_min, "net": net_min, "valuable": net_min * Q,
                    "failures": failures, "repair": repair})
    if errors:
        raise ValidationFailed(errors)
    # Fleet figures are ratios of totals (time-weighted), so that A × P × Q equals the fleet OEE exactly:
    # A = Σ run / Σ planned, P = Σ net / Σ run, Q = Σ valuable / Σ net, OEE = Σ valuable / Σ planned.
    tot_planned = sum(o["planned"] for o in out)
    tot_run = sum(o["run"] for o in out)
    tot_net = sum(o["net"] for o in out)
    tot_valuable = sum(o["valuable"] for o in out)
    fleet = {"A": tot_run / tot_planned, "P": tot_net / tot_run if tot_run else 0.0,
             "Q": tot_valuable / tot_net if tot_net else 0.0, "OEE": tot_valuable / tot_planned}
    w = lambda key: fleet[key]
    res = Result()
    res.metric("oee_pct", L("OEE (time-weighted)", "الفعالية الكلية للمعدات (مرجّحة بالزمن)"), w("OEE") * 100, "%", 1, display=pct(w("OEE") * 100))
    res.metric("availability_pct", L("Availability", "الإتاحة"), w("A") * 100, "%", 1, display=pct(w("A") * 100))
    res.metric("performance_pct", L("Performance", "الأداء"), w("P") * 100, "%", 1, display=pct(w("P") * 100))
    res.metric("quality_pct", L("Quality", "الجودة"), w("Q") * 100, "%", 1, display=pct(w("Q") * 100))
    tot_failures = sum(o["failures"] for o in out)
    if tot_failures:
        # MTBF = total operating time ÷ total failures; MTTR = total repair time ÷ total failures (not averages of machines)
        res.metric("mtbf_min", L("MTBF (mean time between failures)", "متوسط الزمن بين الأعطال"), tot_run / tot_failures, "min", 0)
        res.metric("mttr_min", L("MTTR (mean time to repair)", "متوسط زمن الإصلاح"), sum(o["repair"] for o in out) / tot_failures, "min", 1)
    res.table("machines", L("Equipment", "المعدات"), [
        ("machine", L("Equipment", "المعدة")), ("A", L("Availability %", "الإتاحة %")), ("P", L("Performance %", "الأداء %")), ("Q", L("Quality %", "الجودة %")),
        ("OEE", L("OEE %", "الفعالية %")), ("mtbf", L("MTBF (min)", "MTBF (د)")), ("mttr", L("MTTR (min)", "MTTR (د)")),
    ], [{"machine": o["machine"], "A": round(o["A"] * 100, 1), "P": round(o["P"] * 100, 1), "Q": round(o["Q"] * 100, 1), "OEE": round(o["OEE"] * 100, 1),
         "mtbf": round(o["mtbf"], 1) if o["mtbf"] else None, "mttr": round(o["mttr"], 1) if o["mttr"] else None} for o in out])

    def build(lang):
        names = [o["machine"] for o in out]
        data = [F.bar(names, [round(o[k] * 100, 1) for o in out], lbl, c) for k, lbl, c in [
            ("A", F.tr(lang, "Availability", "الإتاحة"), F.INFO), ("P", F.tr(lang, "Performance", "الأداء"), F.AMBER),
            ("Q", F.tr(lang, "Quality", "الجودة"), F.ACCENT_SOFT), ("OEE", "OEE", F.ACCENT)]]
        lay = F.layout(None, "%", height=360, y_range=[0, 105], barmode="group")
        return F.figure(data, F.with_lines(lay, F.hline(85, F.MUTED, F.tr(lang, "World class 85%", "المستوى العالمي 85%"))))

    res.chart("oee", L("OEE by equipment", "الفعالية حسب المعدة"), build)
    oee = w("OEE") * 100
    res.insight("positive" if oee >= 85 else "warning" if oee >= 60 else "critical",
                f"Weighted OEE is {oee:.1f}% (world class ≈ 85%, typical ≈ 60%).", f"الفعالية الكلية المرجحة {oee:.1f}% (المستوى العالمي ≈ 85%، والمعتاد ≈ 60%).", key="oee")
    losses = {"A": L("availability (breakdowns, setups)", "الإتاحة (الأعطال والتجهيز)"), "P": L("performance (slow cycles, small stops)", "الأداء (بطء الدورات والتوقفات القصيرة)"),
              "Q": L("quality (scrap, rework)", "الجودة (الهالك وإعادة العمل)")}
    worst = min(("A", "P", "Q"), key=lambda k: w(k))
    res.insight("info", f"The biggest loss is in {losses[worst]['en']} at {w(worst) * 100:.1f}%.", f"أكبر خسارة في {losses[worst]['ar']} بنسبة {w(worst) * 100:.1f}%.", key="loss")
    low = min(out, key=lambda o: o["OEE"])
    if len(out) > 1:
        res.insight("info", f"Lowest OEE: {low['machine']} ({low['OEE'] * 100:.1f}%).", f"أدنى فعالية: {low['machine']} ({low['OEE'] * 100:.1f}%).", key="lowest")
    return res


TPM_SPEC = ToolSpec("tpm-metrics", [
    Field("machine", L("Equipment", "المعدة"), "string", aliases=["equipment", "asset", "line", "الآلة", "الخط"]),
    Field("planned_time_min", L("Planned production time (min)", "زمن الإنتاج المخطط (د)"), "number", min=0.001, aliases=["planned time", "planned", "الزمن المخطط"]),
    Field("downtime_min", L("Downtime (min)", "زمن التوقف (د)"), "number", required=False, min=0, aliases=["downtime", "stops", "التوقف"]),
    Field("ideal_cycle_time_s", L("Ideal cycle time (s/unit)", "زمن الدورة المثالي (ث/وحدة)"), "number", min=0.0001, aliases=["ideal cycle time", "ideal ct", "زمن الدورة المثالي"]),
    Field("total_count", L("Total units produced", "إجمالي الوحدات المنتجة"), "number", min=0, aliases=["total", "produced", "output", "الإنتاج"]),
    Field("good_count", L("Good units", "الوحدات السليمة"), "number", min=0, aliases=["good", "ok", "السليم"]),
    Field("failures", L("Number of breakdowns", "عدد الأعطال"), "number", required=False, min=0, aliases=["breakdowns", "failures", "الأعطال"]),
    Field("repair_time_min", L("Repair time (min)", "زمن الإصلاح (د)"), "number", required=False, min=0, aliases=["repair", "repair time", "الإصلاح"]),
], run_tpm, min_rows=1, example_rows=[
    {"machine": "Press 1", "planned_time_min": 450, "downtime_min": 47, "ideal_cycle_time_s": 1.0, "total_count": 19271, "good_count": 18848, "failures": 3, "repair_time_min": 35},
    {"machine": "Press 2", "planned_time_min": 450, "downtime_min": 22, "ideal_cycle_time_s": 1.2, "total_count": 18900, "good_count": 18700, "failures": 1, "repair_time_min": 15},
    {"machine": "Robot cell", "planned_time_min": 450, "downtime_min": 80, "ideal_cycle_time_s": 30, "total_count": 640, "good_count": 610, "failures": 4, "repair_time_min": 60},
])


# --------------------------------------------------------------------------- 5S audit

FIVE_S = [opt("sort", "Sort", "الفرز", "seiri", "1s", "تصنيف", "فرز"), opt("set", "Set in order", "الترتيب", "seiton", "2s", "set in order", "ترتيب", "تنظيم"),
          opt("shine", "Shine", "التنظيف", "seiso", "3s", "clean", "تنظيف", "نظافة"), opt("standardize", "Standardize", "التوحيد", "seiketsu", "4s", "standardise", "توحيد", "تقييس"),
          opt("sustain", "Sustain", "الاستدامة", "shitsuke", "5s", "discipline", "استدامة", "انضباط")]
S_LABEL = {o["value"]: o["label"] for o in FIVE_S}


def run_5s(rows, params, ctx) -> Result:
    max_score = float(params.get("max_score") or 5)
    for r in rows:
        if r["score"] > max_score:
            raise ValidationFailed([err("score_gt_max", f"Score {fmt(r['score'])} is above the maximum ({fmt(max_score)}).",
                                        f"الدرجة {fmt(r['score'])} أعلى من الحد الأقصى ({fmt(max_score)}).", row=r["_row"], column="score")])
    by_s = defaultdict(list)
    by_area = OrderedDict()
    for r in rows:
        by_s[r["s"]].append(r["score"])
        by_area.setdefault(r["area"], defaultdict(list))[r["s"]].append(r["score"])
    s_pct = {s: sum(v) / len(v) / max_score * 100 for s, v in by_s.items()}
    overall = sum(r["score"] for r in rows) / len(rows) / max_score * 100
    res = Result()
    res.metric("overall_pct", L("Overall 5S score", "درجة 5S الكلية"), overall, "%", 1, display=pct(overall))
    res.metric("areas", L("Areas audited", "المناطق المدققة"), len(by_area))
    weakest = min(s_pct, key=s_pct.get)
    res.metric("weakest_s", L("Weakest pillar", "أضعف ركيزة"), weakest, display=S_LABEL[weakest])
    for o in FIVE_S:
        if o["value"] in s_pct:
            res.metric(f"{o['value']}_pct", o["label"], s_pct[o["value"]], "%", 1, display=pct(s_pct[o["value"]]))
    area_rows = []
    for area, ss in by_area.items():
        row = {"area": area}
        allv = []
        for o in FIVE_S:
            v = ss.get(o["value"])
            row[o["value"]] = round(sum(v) / len(v) / max_score * 100, 1) if v else None
            allv += v or []
        row["total"] = round(sum(allv) / len(allv) / max_score * 100, 1)
        area_rows.append(row)
    res.table("areas", L("Score by area (%)", "الدرجة حسب المنطقة (%)"), [("area", L("Area", "المنطقة"))] + [(o["value"], o["label"]) for o in FIVE_S] + [("total", L("Total", "الإجمالي"))], area_rows)

    def bars(lang):
        keys = [o["value"] for o in FIVE_S if o["value"] in s_pct]
        return F.figure([F.bar([S_LABEL[k][lang] for k in keys], [round(s_pct[k], 1) for k in keys], "%", [F.DANGER if k == weakest else F.ACCENT for k in keys])],
                        F.layout(None, "%", height=320, legend=False, y_range=[0, 105]))

    def heat(lang):
        keys = [o["value"] for o in FIVE_S]
        z = [[r[k] if r[k] is not None else 0 for k in keys] for r in area_rows]
        text = [[fmt(r[k]) if r[k] is not None else "—" for k in keys] for r in area_rows]
        return F.figure([F.heatmap(z, [S_LABEL[k][lang] for k in keys], [r["area"] for r in area_rows], "5S", text=text, zmin=0, zmax=100)],
                        F.layout(None, None, height=max(260, 60 * len(area_rows) + 120), legend=False, x_type="category", y_type="category"))

    res.chart("pillars", L("Score by pillar", "الدرجة حسب الركيزة"), bars)
    res.chart("heatmap", L("Area × pillar", "المنطقة × الركيزة"), heat)
    res.insight("positive" if overall >= 80 else "warning" if overall >= 60 else "critical", f"Overall 5S level: {overall:.0f}%.", f"مستوى 5S الكلي: {overall:.0f}%.", key="overall")
    res.insight("info", f"Weakest pillar: {S_LABEL[weakest]['en']} ({s_pct[weakest]:.0f}%). Focus the next audit actions there.",
                f"أضعف ركيزة: {S_LABEL[weakest]['ar']} ({s_pct[weakest]:.0f}%). ركّز إجراءات التدقيق القادم عليها.", key="weakest")
    missing = [o for o in FIVE_S if o["value"] not in s_pct]
    if missing:
        res.insight("warning", f"Not audited: {join_names([o['label']['en'] for o in missing], 'en')}.", f"لم يتم تدقيق: {join_names([o['label']['ar'] for o in missing], 'ar')}.", key="missing")
    if len(area_rows) > 1:
        low = min(area_rows, key=lambda r: r["total"])
        res.insight("info", f"Lowest area: {low['area']} ({low['total']:.0f}%).", f"أدنى منطقة: {low['area']} ({low['total']:.0f}%).", key="area")
    return res


FIVE_S_SPEC = ToolSpec("5s", [
    Field("area", L("Area", "المنطقة"), "string", aliases=["zone", "cell", "department", "location", "القسم", "الخلية", "الموقع"]),
    Field("s", L("Pillar (S)", "الركيزة (S)"), "select", options=FIVE_S, aliases=["pillar", "5s", "category", "الركيزة", "الفئة"]),
    Field("score", L("Score", "الدرجة"), "number", min=0, aliases=["rating", "points", "التقييم", "النقاط"]),
    Field("note", L("Finding", "الملاحظة"), "string", required=False, aliases=["comment", "observation", "ملاحظة"]),
], run_5s, params=[Field("max_score", L("Maximum score per item", "الدرجة القصوى لكل بند"), "number", required=False, min=1, max=100, default=5)],
    min_rows=1, example_params={"max_score": 5}, example_rows=[
        {"area": a, "s": s, "score": v} for a, vals in [("Assembly", [4, 3, 4, 2, 2]), ("Warehouse", [3, 2, 3, 2, 1]), ("Maintenance", [2, 2, 3, 1, 1])]
        for s, v in zip(["Sort", "Set in order", "Shine", "Standardize", "Sustain"], vals)])


# --------------------------------------------------------------------------- kanban sizing

def run_kanban(rows, params, ctx) -> Result:
    out = []
    for r in rows:
        alpha = (r.get("safety_pct") or 0) / 100
        raw = r["daily_demand"] * r["lead_time_days"] * (1 + alpha) / r["container_qty"]
        cards = max(1, math.ceil(raw - 1e-9))
        out.append({"part": r["part"], "demand": r["daily_demand"], "lead": r["lead_time_days"], "safety": r.get("safety_pct") or 0, "container": r["container_qty"],
                    "raw": raw, "cards": cards, "max_wip": cards * r["container_qty"], "days": cards * r["container_qty"] / r["daily_demand"] if r["daily_demand"] else None})
    res = Result()
    res.metric("parts", L("Part numbers", "أرقام القطع"), len(out))
    res.metric("total_cards", L("Kanban cards in the loop", "بطاقات كانبان في الحلقة"), sum(o["cards"] for o in out))
    res.metric("total_max_wip", L("Maximum inventory (units)", "أقصى مخزون (وحدات)"), sum(o["max_wip"] for o in out))
    res.table("kanban", L("Kanban sizing  N = D × L × (1 + α) ÷ C", "تحديد عدد البطاقات  N = D × L × (1 + α) ÷ C"), [
        ("part", L("Part", "القطعة")), ("demand", L("Daily demand", "الطلب اليومي")), ("lead", L("Replenishment lead time (days)", "زمن التجديد (يوم)")),
        ("safety", L("Safety %", "الأمان %")), ("container", L("Container qty", "سعة الحاوية")), ("raw", L("Exact N", "N الدقيق")),
        ("cards", L("Cards (rounded up)", "البطاقات (بالتقريب للأعلى)")), ("max_wip", L("Max inventory", "أقصى مخزون")), ("days", L("Days of cover", "أيام التغطية")),
    ], [{**o, "raw": round(o["raw"], 3), "days": round(o["days"], 2) if o["days"] else None} for o in out])
    res.chart("cards", L("Cards per part", "البطاقات لكل قطعة"), lambda lang: F.figure(
        [F.bar([o["part"] for o in out], [o["cards"] for o in out], F.tr(lang, "Cards", "البطاقات"), F.ACCENT, text=[str(o["cards"]) for o in out])],
        F.layout(None, F.tr(lang, "Cards", "البطاقات"), height=300, legend=False)))
    big = max(out, key=lambda o: o["days"] or 0)
    res.insight("info", f"{sum(o['cards'] for o in out)} cards cap inventory at {fmt(sum(o['max_wip'] for o in out))} units.",
                f"تحدد {sum(o['cards'] for o in out)} بطاقة سقف المخزون عند {fmt(sum(o['max_wip'] for o in out))} وحدة.", key="total")
    if big["days"] and big["days"] > 5:
        res.insight("warning", f"{big['part']} holds {big['days']:.1f} days of cover — reduce lead time or container size.",
                    f"تحتفظ القطعة {big['part']} بتغطية {big['days']:.1f} يوم؛ خفّض زمن التجديد أو حجم الحاوية.", key="cover")
    rounded = [o for o in out if o["cards"] - o["raw"] > 0.5]
    if rounded:
        res.insight("info", f"Rounding up adds noticeable stock for {join_names([o['part'] for o in rounded], 'en')}; a smaller container would fit demand better.",
                    f"يضيف التقريب للأعلى مخزونًا ملحوظًا للقطع {join_names([o['part'] for o in rounded], 'ar')}؛ الحاوية الأصغر تناسب الطلب أكثر.", key="rounding")
    return res


KANBAN_SPEC = ToolSpec("visual-management-kanban", [
    Field("part", L("Part / item", "القطعة / الصنف"), "string", aliases=["item", "sku", "part number", "الصنف", "رقم القطعة"]),
    Field("daily_demand", L("Daily demand (units)", "الطلب اليومي (وحدات)"), "number", min=0.0001, aliases=["demand", "usage", "الطلب", "الاستهلاك"]),
    Field("lead_time_days", L("Replenishment lead time (days)", "زمن التجديد (أيام)"), "number", min=0.001, aliases=["lead time", "lt", "زمن التوريد"]),
    Field("safety_pct", L("Safety factor %", "عامل الأمان %"), "number", required=False, min=0, max=200, default=0, aliases=["safety", "alpha", "الأمان"]),
    Field("container_qty", L("Units per container", "الوحدات في الحاوية"), "number", min=1, aliases=["container", "bin size", "pack", "السعة", "العبوة"]),
], run_kanban, min_rows=1, example_rows=[
    {"part": "Bracket A12", "daily_demand": 480, "lead_time_days": 1.5, "safety_pct": 10, "container_qty": 60},
    {"part": "Bolt M8", "daily_demand": 2400, "lead_time_days": 3, "safety_pct": 15, "container_qty": 1000},
    {"part": "Housing H3", "daily_demand": 120, "lead_time_days": 2, "safety_pct": 20, "container_qty": 12},
])


# --------------------------------------------------------------------------- kaizen / gemba walk

WASTES = [opt("defects", "Defects", "العيوب", "defect", "rework", "scrap"), opt("overproduction", "Overproduction", "الإنتاج الزائد", "over production"),
          opt("waiting", "Waiting", "الانتظار", "wait", "idle", "انتظار"), opt("talent", "Unused talent", "المواهب غير المستغلة", "non-utilized talent", "skills", "people"),
          opt("transport", "Transport", "النقل", "transportation", "conveyance", "نقل"), opt("inventory", "Inventory", "المخزون", "stock", "wip", "مخزون"),
          opt("motion", "Motion", "الحركة", "movement", "walking", "حركة"), opt("extra_processing", "Extra processing", "المعالجة الزائدة", "over processing", "overprocessing")]
WASTE_L = {o["value"]: o["label"] for o in WASTES}


def run_kaizen(rows, params, ctx) -> Result:
    better = params.get("better") or "lower"
    counts = defaultdict(int)
    for r in rows:
        counts[r["waste"]] += 1
    improvements = []
    for r in rows:
        b, a = r.get("before"), r.get("after")
        if b is not None and a is not None and b != 0:
            change = (b - a) / abs(b) * 100 if better == "lower" else (a - b) / abs(b) * 100
            improvements.append({"observation": r["observation"], "before": b, "after": a, "improvement": change, "unit": r.get("unit") or ""})
    res = Result()
    res.metric("observations", L("Observations", "الملاحظات"), len(rows))
    top = max(counts, key=counts.get)
    res.metric("top_waste", L("Most frequent waste", "الهدر الأكثر تكرارًا"), top, display=WASTE_L[top])
    if improvements:
        avg = sum(i["improvement"] for i in improvements) / len(improvements)
        res.metric("avg_improvement_pct", L("Average improvement", "متوسط التحسن"), avg, "%", 1, display=pct(avg))
        res.metric("improved_items", L("Items with measured results", "بنود بنتائج مقيسة"), len(improvements))
    res.table("observations", L("Gemba observations", "ملاحظات الجمبا"), [
        ("observation", L("Observation", "الملاحظة")), ("waste", L("Waste", "الهدر")), ("before", L("Before", "قبل")), ("after", L("After", "بعد")),
        ("unit", L("Unit", "الوحدة")), ("improvement", L("Improvement %", "التحسن %")),
    ], [{"observation": r["observation"], "waste": WASTE_L[r["waste"]], "before": r.get("before"), "after": r.get("after"), "unit": r.get("unit") or "",
         "improvement": next((round(i["improvement"], 1) for i in improvements if i["observation"] == r["observation"]), None)} for r in rows])
    order = sorted(counts, key=lambda k: -counts[k])
    res.chart("wastes", L("Observations by waste type", "الملاحظات حسب نوع الهدر"), lambda lang: F.figure(
        [F.bar([WASTE_L[k][lang] for k in order], [counts[k] for k in order], F.tr(lang, "Observations", "الملاحظات"), F.ACCENT)],
        F.layout(None, F.tr(lang, "Observations", "الملاحظات"), height=300, legend=False)))
    if improvements:
        res.chart("improvement", L("Before vs. after", "قبل مقابل بعد"), lambda lang: F.figure(
            [F.bar([F.short(i["observation"], 22) for i in improvements], [round(i["improvement"], 1) for i in improvements], "%",
                   [F.ACCENT if i["improvement"] > 0 else F.DANGER for i in improvements])],
            F.layout(None, F.tr(lang, "Improvement %", "التحسن %"), height=300, legend=False)))
    res.insight("info", f"Most observed waste: {WASTE_L[top]['en']} ({counts[top]} of {len(rows)} observations).",
                f"أكثر هدر ملاحظ: {WASTE_L[top]['ar']} ({counts[top]} من {len(rows)} ملاحظة).", key="top")
    worse = [i for i in improvements if i["improvement"] < 0]
    if worse:
        res.insight("warning", f"{len(worse)} item(s) got worse after the change: {join_names([i['observation'] for i in worse], 'en')}.",
                    f"{len(worse)} بند ساء بعد التغيير: {join_names([i['observation'] for i in worse], 'ar')}.", key="worse")
    if improvements and not worse:
        res.insight("positive", "Every measured change improved the result. Standardise them (SDCA) so the gains hold.",
                    "حسّن كل تغيير مقيس النتيجة. وحّد هذه التغييرات (SDCA) لضمان استمرار المكاسب.", key="standardise")
    pending = len(rows) - len(improvements)
    if pending:
        res.insight("info", f"{pending} observation(s) have no before/after measurement yet.", f"{pending} ملاحظة بلا قياس قبل/بعد حتى الآن.", key="pending")
    return res


KAIZEN_SPEC = ToolSpec("kaizen-gemba", [
    Field("observation", L("Observation", "الملاحظة"), "string", aliases=["finding", "issue", "description", "الوصف", "المشكلة"]),
    Field("waste", L("Waste type", "نوع الهدر"), "select", options=WASTES, aliases=["muda", "type", "category", "الفئة"]),
    Field("before", L("Measure before", "القياس قبل"), "number", required=False, aliases=["baseline", "قبل"]),
    Field("after", L("Measure after", "القياس بعد"), "number", required=False, aliases=["result", "بعد"]),
    Field("unit", L("Unit", "الوحدة"), "string", required=False, aliases=["units", "الوحدات"]),
], run_kaizen, params=[Field("better", L("Which direction is better?", "أي اتجاه أفضل؟"), "select", required=False, default="lower", options=[
    opt("lower", "Lower is better (time, defects)", "الأقل أفضل (الوقت، العيوب)"), opt("higher", "Higher is better (output)", "الأعلى أفضل (الإنتاج)")])],
    min_rows=1, example_params={"better": "lower"}, example_rows=[
        {"observation": "Operator walks to fetch fixtures", "waste": "Motion", "before": 38, "after": 12, "unit": "s/cycle"},
        {"observation": "Parts wait for forklift", "waste": "Waiting", "before": 25, "after": 10, "unit": "min/shift"},
        {"observation": "Batch of 500 built ahead of orders", "waste": "Overproduction", "before": 500, "after": 150, "unit": "units"},
        {"observation": "Rework of loose clips", "waste": "Defects", "before": 2.4, "after": 0.8, "unit": "%"},
        {"observation": "Double data entry in two systems", "waste": "Extra processing"},
        {"observation": "Second walk to the paint store", "waste": "Motion", "before": 120, "after": 60, "unit": "m"},
    ])
