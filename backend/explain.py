"""Facts that explain one interests result, in words a student understands. No model.

The «ليه طلعلي المسارات دي؟» button sends the student's answers (not the result) to the
chat. The server scores them again with the same rules as the result page, so the
explanation always matches what the student saw. The model only puts these facts into
friendly words; `fallback_text` says the same thing when the model is unavailable.
"""

import math
from collections import Counter

from pathway_fit import RULES, suggest
from riasec import ITEMS, SCALE, score

# Everyday names for the six interest areas (no theory letters or English terms).
FRIENDLY = {
    "R": ("الشغل العملي والتقني", "hands-on and technical work"),
    "I": ("البحث والعلوم", "research and science"),
    "A": ("الفن والإبداع", "art and creativity"),
    "S": ("مساعدة الناس", "helping people"),
    "E": ("القيادة والإدارة والبيع", "leading, managing and selling"),
    "C": ("التنظيم والقوانين والأرقام", "organising, rules and numbers"),
}
SCALE_EN = {1: "dislike a lot", 2: "dislike", 3: "neutral", 4: "like", 5: "like a lot"}
NEEDS_SHARE = 0.2   # an interest "matters" for a pathway when it is ≥ 20% of its majors' codes


PATH_EN = {"الطب": "Medicine and Life Sciences", "الهندسة": "Engineering and Computer Science",
           "الأعمال": "Business", "الآداب": "Arts and Humanities"}


def _short(name: str) -> str:
    return name.replace("مسار ", "")


def _name_en(name: str) -> str:
    return next((en for key, en in PATH_EN.items() if key in name), _short(name))


def _join(words: list[str], en: bool) -> str:
    if len(words) < 2:
        return "".join(words)
    return (", ".join(words[:-1]) + " and " + words[-1]) if en else ("، ".join(words[:-1]) + " و" + words[-1])


def page_percent(value: float) -> int:
    """Percentage rounded like the result page (JavaScript Math.round: .5 goes up).

    Python's round() sends .5 to the even number (22.5 -> 22), so the explanation could
    say 22% while the page shows 23%.
    """
    return math.floor(value * 100 + 0.5)


def pathway_needs() -> dict[str, list[str]]:
    """Interest letters that matter most for each pathway, from the documented rule table.

    Letters are weighted by position in each major's code (first letter counts most).
    """
    needs = {}
    for name, majors in RULES["pathways"].items():
        weights = Counter()
        for major in majors:
            for i, letter in enumerate(major["code"]):
                weights[letter] += (3, 2, 1, 1)[min(i, 3)]
        total = sum(weights.values())
        needs[name] = [t for t, w in weights.most_common() if w / total >= NEEDS_SHARE]
    return needs


def build_facts(answers: dict[str, int], skipped: list[str] | None = None,
                priority: str | None = None) -> dict:
    """Same scoring as /riasec/score, turned into plain facts for the explanation."""
    result = score(answers, skipped=skipped, priority=priority)
    suggestion = suggest(result["ranking"])
    top3 = result["ranking"][:3]
    needs = pathway_needs()
    ranked = sorted(suggestion["scores"].items(), key=lambda kv: -kv[1])

    def area(t):
        items = [i for i in ITEMS if i["type"] == t]
        return {
            "name_ar": FRIENDLY[t][0], "name_en": FRIENDLY[t][1],
            "percent": result["percent"].get(t),
            "answers": [{"question_ar": i["ar"], "question_en": i["en"],
                         "answer_ar": SCALE[answers[i["id"]]] if i["id"] in answers else "اتخطّى",
                         "answer_en": SCALE_EN[answers[i["id"]]] if i["id"] in answers else "skipped"}
                        for i in items],
        }

    pathways = []
    for rank, (name, value) in enumerate(ranked, start=1):
        pathways.append({
            "rank": rank, "name_ar": _short(name), "name_en": _name_en(name), "percent": page_percent(value),
            "matching_interests": [FRIENDLY[t][0] for t in needs[name] if t in top3],
            "missing_interests": [FRIENDLY[t][0] for t in needs[name] if t not in top3],
            "matching_en": [FRIENDLY[t][1] for t in needs[name] if t in top3],
            "missing_en": [FRIENDLY[t][1] for t in needs[name] if t not in top3],
        })
    relevant = list(dict.fromkeys(top3 + [t for n in needs.values() for t in n]))
    facts = {
        "pathways": pathways,
        "close_together": suggestion["close"],
        "top_interests": [FRIENDLY[t][0] for t in top3],
        "top_interests_en": [FRIENDLY[t][1] for t in top3],
        "interest_areas": {t: area(t) for t in relevant if t in result["percent"]},
        "answered": result["answered"], "total_questions": len(ITEMS),
        "tentative": result["answered"] < len(ITEMS),
    }
    if priority:
        base = suggest(score(answers, skipped=skipped)["ranking"])
        facts["priority"] = {
            "interest_ar": FRIENDLY[priority][0], "interest_en": FRIENDLY[priority][1],
            "first_without_priority": _short(base["nearest"][0]),
            "first_without_priority_en": _name_en(base["nearest"][0]),
            "changed_first": base["nearest"][0] != suggestion["nearest"][0],
        }
    return facts


def notes_text(facts: dict, lang: str = "ar") -> str:
    """Fixed opening lines (tentative result, priority that changed the first pathway).

    Written by the app, not the model, so they are always said and always exact.
    """
    en = lang == "en"
    lines = []
    if facts["tentative"]:
        lines.append(f"This is a tentative result from {facts['answered']} of {facts['total_questions']} questions; answering the rest makes it more accurate."
                     if en else f"دي نتيجة مبدئية من {facts['answered']} سؤال بس من {facts['total_questions']}، ولو كمّلت باقي الأسئلة هتبقى أدق.")
    pr = facts.get("priority")
    if pr and pr["changed_first"]:
        new_first = facts["pathways"][0]
        lines.append(f"The first pathway changed from {pr['first_without_priority_en']} to {new_first['name_en']} because you chose \"{pr['interest_en']}\" as most important, not because of your answers."
                     if en else f"المسار الأول اتغيّر من «{pr['first_without_priority']}» لـ«{new_first['name_ar']}» لأنك اخترت «{pr['interest_ar']}» كأهم اهتمام، مش بسبب إجاباتك.")
    return "\n".join(lines)


def fallback_text(facts: dict, lang: str = "ar") -> str:
    """Plain explanation from the facts, used when the AI model is not available."""
    en = lang == "en"
    p = facts["pathways"]
    notes = notes_text(facts, lang)
    lines = [notes] if notes else []
    top = _join(facts["top_interests_en"] if en else facts["top_interests"], en)
    lines.append(f"Your strongest interests were: {top}." if en else f"أكتر اهتمامات ظهرت في إجاباتك: {top}.")
    for item in p:
        match = _join(item["matching_en"] if en else item["matching_interests"], en)
        miss = _join(item["missing_en"] if en else item["missing_interests"], en)
        if en:
            why = (f"it shares {match} with you" if match else "it shares little with your strongest interests")
            if miss:
                why += f"; it also needs {miss}, which was lower in your answers"
            lines.append(f"{item['rank']}. {item['name_en']} ({item['percent']}%): {why}.")
        else:
            why = (f"فيه {match} زي اهتماماتك" if match else "مش قريب أوي من أقوى اهتماماتك")
            if miss:
                why += f"، ومحتاج كمان {miss} ودي كانت أقل في إجاباتك"
            lines.append(f"{item['rank']}. {item['name_ar']} ({item['percent']}%): {why}.")
    lines.append("This only describes your interests from 18 short questions. The choice is yours and your family's; talk it over with the school counsellor."
                 if en else "ده وصف لاهتماماتك من 18 سؤال قصيرين بس، والقرار ليك ولأسرتك. اتكلم فيه مع المرشد في المدرسة.")
    return "\n".join(lines)
