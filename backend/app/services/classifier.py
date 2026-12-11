"""Rule-based, bilingual problem classifier and tool recommender.

Scores every tool by (a) keyword phrases from the catalog found in the description, (b) category-level cue
words, (c) the kind of data the user says they have, and (d) a small preference for tools with a working engine.
Returns the top tool plus alternatives, each with a reason in English and Arabic.
"""
from __future__ import annotations

import re
from typing import Any

from ..catalog import CATEGORIES, TOOLS
from ..engine.registry import SPECS, status_of
from .mapping import header_fit

CATEGORY_CUES: dict[str, dict[str, list[str]]] = {
    "statistical": {"en": ["data", "measure", "measurement", "variation", "average", "mean", "statistic", "sample", "percent", "rate", "spec", "tolerance", "count", "number of"],
                    "ar": ["بيانات", "قياس", "تباين", "متوسط", "إحصاء", "عينة", "نسبة", "معدل", "مواصفة", "تفاوت", "عدد"]},
    "root_cause": {"en": ["root cause", "why", "cause", "keeps happening", "recurring", "complaint", "failure", "problem"],
                   "ar": ["السبب الجذري", "لماذا", "سبب", "يتكرر", "متكرر", "شكوى", "فشل", "مشكلة"]},
    "planning": {"en": ["plan", "project", "decide", "choose", "ideas", "team", "prioritize", "action plan", "schedule"],
                 "ar": ["خطة", "مشروع", "نقرر", "اختيار", "أفكار", "الفريق", "أولويات", "جدول"]},
    "strategic": {"en": ["strategy", "market", "competitor", "competition", "business", "external", "growth", "industry"],
                  "ar": ["استراتيجية", "السوق", "منافس", "المنافسة", "الأعمال", "خارجي", "النمو", "القطاع"]},
    "design_risk": {"en": ["risk", "design", "new product", "failure mode", "safety", "hazard", "reliability", "development"],
                    "ar": ["خطر", "مخاطر", "تصميم", "منتج جديد", "نمط الفشل", "السلامة", "اعتمادية", "تطوير"]},
    "lean_ci": {"en": ["waste", "lean", "efficiency", "improve", "kaizen", "downtime", "changeover", "setup", "machine", "workplace", "standard"],
                "ar": ["هدر", "رشيق", "كفاءة", "تحسين", "كايزن", "توقف", "تبديل", "تجهيز", "آلة", "مكان العمل", "معيار"]},
    "customer": {"en": ["customer", "client", "satisfaction", "survey", "feedback", "needs", "expectations"],
                 "ar": ["عميل", "العملاء", "رضا", "استبيان", "آراء", "احتياجات", "توقعات"]},
    "flow_value": {"en": ["flow", "process steps", "lead time", "walking", "layout", "bottleneck", "queue", "value stream", "scope"],
                   "ar": ["تدفق", "خطوات العملية", "زمن التدفق", "المشي", "المخطط", "اختناق", "طابور", "تدفق القيمة", "نطاق"]},
}

DATA_TYPES: dict[str, dict[str, Any]] = {
    "counts": {"label": {"en": "counts by category", "ar": "أعداد حسب الفئة"}, "tools": {"pareto": 4, "checksheets": 2.5, "control-charts-attributes": 1}},
    "counts_over_time": {"label": {"en": "defect counts over time", "ar": "أعداد العيوب عبر الزمن"}, "tools": {"control-charts-attributes": 4, "run-chart": 1.5, "checksheets": 1.5}},
    "measurements": {"label": {"en": "measured values", "ar": "قيم مقيسة"},
                     "tools": {"control-charts-variables": 3, "histogram": 2.5, "process-capability": 2.5, "run-chart": 1.5, "box-plot": 1}},
    "groups": {"label": {"en": "measurements for several groups", "ar": "قياسات لعدة مجموعات"}, "tools": {"box-plot": 3, "anova": 3, "hypothesis-testing": 2.5}},
    "pairs": {"label": {"en": "paired X–Y values", "ar": "قيم مزدوجة X–Y"}, "tools": {"scatter": 3.5, "regression": 3}},
    "ideas": {"label": {"en": "ideas or possible causes", "ar": "أفكار أو أسباب محتملة"}, "tools": {"fishbone": 3.5, "affinity": 2, "5-whys": 2, "brainstorming": 1.5}},
    "steps_times": {"label": {"en": "process steps with times", "ar": "خطوات العملية مع الأزمنة"}, "tools": {"vsm": 4, "smed": 2, "arrow-diagram": 1}},
    "locations": {"label": {"en": "movements between locations", "ar": "حركات بين مواقع"}, "tools": {"spaghetti-diagram": 4.5}},
    "risks": {"label": {"en": "a list of risks or failure modes", "ar": "قائمة مخاطر أو أنماط فشل"}, "tools": {"pfmea": 3, "risk-matrix": 3, "dfmea": 2}},
    "survey": {"label": {"en": "survey answers", "ar": "إجابات استبيان"}, "tools": {"voc-surveys": 3.5, "kano": 2.5}},
    "machines": {"label": {"en": "equipment time and output", "ar": "أزمنة المعدات وإنتاجها"}, "tools": {"tpm-metrics": 4.5}},
    "none": {"label": {"en": "no data yet", "ar": "لا توجد بيانات بعد"}, "tools": {"fishbone": 1, "checksheets": 1.5, "brainstorming": 1, "flowchart": 1}},
}

GOALS = {
    "find_cause": {"root_cause": 2.0},
    "prioritise": {"tools": {"pareto": 2.0, "prioritization-matrix": 1.5, "risk-matrix": 1.0}},
    "monitor": {"tools": {"control-charts-variables": 2.0, "control-charts-attributes": 2.0, "run-chart": 1.5}},
    "reduce_risk": {"design_risk": 2.0},
    "improve_flow": {"flow_value": 1.5, "lean_ci": 1.0},
    "understand_customer": {"customer": 2.0},
    "plan": {"planning": 1.5},
}


def normalise(text: str) -> str:
    s = (text or "").lower()
    s = re.sub(r"[ً-ْـ]", "", s)
    s = s.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ى", "ي").replace("ة", "ه")
    s = re.sub(r"[^\w\s/+.-]", " ", s)
    return " " + re.sub(r"\s+", " ", s).strip() + " "


def _phrase_in(phrase: str, text: str) -> bool:
    p = normalise(phrase).strip()
    if not p:
        return False
    if re.search(r"[؀-ۿ]", p):
        # Arabic: allow attached prefixes (ال، و، ب، ل) and suffixes by substring match on word starts
        return re.search(r"(?:^|\s)(?:و|ف|ب|ل|ال|وال|بال|لل)?" + re.escape(p.removeprefix("ال")), text) is not None
    return re.search(r"(?<![a-z0-9])" + re.escape(p) + r"(?:s|es|ed|ing)?(?![a-z0-9])", text) is not None


def classify(description: str, context: dict[str, Any] | None = None, limit: int = 5) -> dict[str, Any]:
    context = context or {}
    text = normalise(" ".join(str(v) for v in [description, context.get("process"), context.get("product"), context.get("goal_text")] if v))
    cat_scores = {c: 0.0 for c in CATEGORIES}
    cat_hits: dict[str, list[str]] = {c: [] for c in CATEGORIES}
    for cat, cues in CATEGORY_CUES.items():
        for lang in ("en", "ar"):
            for cue in cues[lang]:
                if _phrase_in(cue, text):
                    cat_scores[cat] += 1.0
                    cat_hits[cat].append(cue)
    profile = context.get("data_profile") if isinstance(context.get("data_profile"), dict) else None
    data_type = context.get("data_type") if context.get("data_type") in DATA_TYPES else None
    if profile and not data_type and len(profile.get("sheet_profiles") or [profile]) <= 1:
        data_type = infer_data_type(profile)  # with several sheets the per-sheet column fit below is more reliable
    goal = GOALS.get(context.get("goal") or "", {})
    file_fit: dict[str, float] = {}
    fit_sheet: dict[str, dict] = {}
    if profile:
        sheets = profile.get("sheet_profiles") or [profile]
        all_headers: list[str] = []
        for sp in sheets:
            headers = [str(h) for h in sp.get("headers", [])]
            numeric = [bool(c.get("numeric")) for c in sp.get("columns", [])]
            all_headers += headers
            for slug, spec in SPECS.items():
                f = header_fit(spec, headers, numeric)
                if f > file_fit.get(slug, 0.0):
                    file_fit[slug], fit_sheet[slug] = f, sp
        header_text = normalise(" ".join(all_headers))
        # column names also count as words of the description (e.g. a "Defect type" column)
        text = text + header_text
    scored = []
    for tool in TOOLS:
        hits = [kw for lang in ("en", "ar") for kw in tool.keywords[lang] if _phrase_in(kw, text)]
        score = 2.5 * len(hits) + (1.5 * len(hits[0].split()) if hits else 0)
        score += 0.6 * cat_scores[tool.category]
        data_bonus = DATA_TYPES[data_type]["tools"].get(tool.slug, 0) if data_type else 0
        score += data_bonus
        fit = file_fit.get(tool.slug, 0.0)
        if fit >= 0.5:
            score += 5.0 * fit
        score += goal.get(tool.category, 0) + goal.get("tools", {}).get(tool.slug, 0)
        if status_of(tool.slug) == "working":
            score += 0.4
        scored.append((score, tool, hits, (data_bonus, fit)))
    scored.sort(key=lambda s: (-s[0], s[1].number))
    best_cat = max(cat_scores, key=lambda c: (cat_scores[c], c == scored[0][1].category))
    matched_any = scored[0][0] > 1.0
    if not matched_any:
        defaults = ["fishbone", "pareto", "checksheets", "5-whys", "pdca"]
        scored = sorted(scored, key=lambda s: defaults.index(s[1].slug) if s[1].slug in defaults else 99)
    top = scored[:limit]
    max_score = max(top[0][0], 1e-9)
    recs = []
    for rank, (score, tool, hits, (data_bonus, fit)) in enumerate(top, start=1):
        recs.append({
            "rank": rank,
            "slug": tool.slug,
            "name": tool.name,
            "category": tool.category,
            "status": status_of(tool.slug),
            "score": round(score, 2),
            "confidence": round(min(1.0, score / max_score) * (1.0 if matched_any else 0.35), 2),
            "matched_terms": hits[:6],
            "file_fit": round(fit, 2),
            "reason": _reason(tool, hits, data_type if data_bonus else None, matched_any, fit, fit_sheet.get(tool.slug)),
        })
    detected = best_cat if cat_scores[best_cat] > 0 else recs[0]["category"]
    return {
        "category": detected,
        "category_label": CATEGORIES[detected],
        "category_scores": {k: round(v, 2) for k, v in cat_scores.items()},
        "matched": matched_any,
        "top": recs[0],
        "alternatives": recs[1:],
        "method": "rules",
        "used_file": bool(profile),
        "inferred_data_type": data_type,
    }


def _reason(tool, hits: list[str], data_type: str | None, matched: bool, fit: float = 0.0, profile: dict | None = None) -> dict[str, str]:
    en, ar = [], []
    if fit >= 0.5 and profile:
        cols = ", ".join(str(h) for h in profile.get("headers", [])[:4])
        where_en = f" in sheet \"{profile['sheet']}\"" if profile.get("sheet") else ""
        where_ar = f" في الورقة \"{profile['sheet']}\"" if profile.get("sheet") else ""
        en.append(f"The columns{where_en} ({cols}) match what this tool needs.")
        ar.append(f"الأعمدة{where_ar} ({cols}) تطابق ما تحتاجه هذه الأداة.")
    if hits:
        quoted = ", ".join(f"“{h}”" for h in hits[:3])
        en.append(f"Your description mentions {quoted}.")
        ar.append(f"يذكر وصفك {'، '.join(f'«{h}»' for h in hits[:3])}.")
    if data_type:
        lbl = DATA_TYPES[data_type]["label"]
        en.append(f"It fits the data you have: {lbl['en']}.")
        ar.append(f"وتناسب البيانات المتوفرة لديك: {lbl['ar']}.")
    if not matched:
        en.append("A good general starting point when the problem is not yet clearly defined.")
        ar.append("نقطة انطلاق عامة جيدة عندما لا تكون المشكلة محددة بوضوح بعد.")
    en.append(tool.when_to_use["en"])
    ar.append(tool.when_to_use["ar"])
    return {"en": " ".join(en), "ar": " ".join(ar)}


def infer_data_type(profile: dict[str, Any]) -> str | None:
    """Guesses the kind of data from the shape of an uploaded table (used when the user did not say)."""
    cols = profile.get("columns") or []
    rows = max(int(profile.get("row_count") or 0), 1)
    if not cols:
        return None
    num = [c for c in cols if c.get("numeric")]
    text = [c for c in cols if not c.get("numeric")]
    names = normalise(" ".join(str(c.get("name", "")) for c in cols))
    if any(_phrase_in(w, names) for w in ("x", "y", "location", "الموقع")) and len(num) >= 2 and text:
        return "locations"
    if any(_phrase_in(w, names) for w in ("severity", "occurrence", "detection", "likelihood", "الشدة", "الحدوث")):
        return "risks"
    if any(_phrase_in(w, names) for w in ("cycle time", "takt", "wip", "زمن الدورة")):
        return "steps_times"
    if any(_phrase_in(w, names) for w in ("downtime", "good", "planned", "التوقف")):
        return "machines"
    if len(text) == 1 and len(num) == 1:
        distinct = text[0].get("distinct", 0)
        return "counts" if distinct >= 0.6 * rows else "groups"
    if not text and len(num) == 1:
        return "measurements"
    if not text and len(num) == 2:
        return "pairs"
    if len(text) >= 1 and not num:
        return "ideas"
    return None
