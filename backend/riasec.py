"""Rule-based interest profile (RIASEC) from the 18REST short form. No model.

Source: 18REST, a short RIASEC-interest measure (PMC6967077), CC BY 4.0,
18 items, 3 per Holland type. Item codes below are the paper's own codes.
The Arabic wording is an Egyptian colloquial translation that a specialist has NOT reviewed.
The paper does not say which Baccalaureate pathway fits which type, so this
module does not recommend a pathway. It only describes interests.

Scoring rule (ours, written down so it can be checked):
  type score = sum of its 3 answers (each 1..5), shown as (sum - 3) / 12 * 100.
  Top code = the three highest types; ties break in R, I, A, S, E, C order.
"""

import json
from pathlib import Path

SOURCE = json.loads(
    (Path(__file__).with_name("data") / "riasec_source.json").read_text(encoding="utf-8")
)

TYPES = {
    "R": "عملي / تقني (Realistic)",
    "I": "بحثي / علمي (Investigative)",
    "A": "فني / إبداعي (Artistic)",
    "S": "اجتماعي (Social)",
    "E": "قيادي / ريادي (Enterprising)",
    "C": "تنظيمي / إداري (Conventional)",
}

SCALE = {1: "مش بحبه خالص", 2: "مش بحبه", 3: "عادي", 4: "بحبه", 5: "بحبه جدًا"}

# (paper item code, type, English wording from the paper, team Arabic translation)
_RAW = [
    ("INT1", "R", "Operate machines for producing machine parts.", "تشغّل ماكينات بتعمل قطع غيار."),
    ("INT4", "R", "Perform maintenance on machines and tools.", "تصلّح الماكينات والعدد وتعملها صيانة."),
    ("INT10", "R", "Calculate the area of geometric figures.", "تحسب مساحة الأشكال الهندسية."),
    ("INT38", "I", "Read scientific papers and books.", "تقرا أبحاث وكتب علمية."),
    ("INT42", "I", "Perform analyses and lab experiments.", "تعمل تحاليل وتجارب في المعمل."),
    ("INT43", "I", "Explain natural physical phenomena.", "تشرح إزاي بتحصل الظواهر الطبيعية والفيزيائية."),
    ("INT30", "A", "Participate in the designing of scenarios for theater pieces.", "تشارك في تصميم ديكور وسيناريو لمسرحية."),
    ("INT31", "A", "Perform an artistic presentation to an audience.", "تقدّم عرض فني قدام جمهور."),
    ("INT32", "A", "Sing in a choir.", "تغني في كورال."),
    ("INT26", "S", "Provide social services in communities and neighborhoods.", "تعمل خدمات اجتماعية لأهل منطقتك وحيّك."),
    ("INT27", "S", "Provide guidance to individuals, groups or population about health and well-being.", "توعّي الناس بالصحة وإزاي ياخدوا بالهم من نفسهم."),
    ("INT28", "S", "Be available to help people.", "تكون موجود دايمًا عشان تساعد الناس."),
    ("INT11", "E", "Take part in strategic planning for companies.", "تشارك في وضع خطة كبيرة لشركة."),
    ("INT13", "E", "Manage goals and performance of work teams.", "تدير فريق شغل وتتابع أهدافه وأداءه."),
    ("INT18", "E", "Negotiate with customers.", "تتفاوض مع العملاء على السعر أو الاتفاق."),
    ("INT48", "C", "Supervise the compliance with laws.", "تتابع إن الكل ملتزم بالقوانين."),
    ("INT52", "C", "Analyze national and international economic scenarios.", "تحلل حالة الاقتصاد في مصر والعالم."),
    ("INT54", "C", "Archive important documents and files.", "ترتّب وتأرشف الورق والملفات المهمة."),
]
ITEMS = [{"id": i, "type": t, "en": en, "ar": ar} for i, t, en, ar in _RAW]
_ORDER = list(TYPES)


def score(answers: dict[str, int]) -> dict:
    """Score a full set of answers. Raises ValueError if anything is missing/invalid."""
    ids = {item["id"] for item in ITEMS}
    unknown = set(answers) - ids
    missing = ids - set(answers)
    if unknown:
        raise ValueError("Unknown item: " + ", ".join(sorted(unknown)))
    if missing:
        raise ValueError("Missing answers for: " + ", ".join(sorted(missing)))
    if any(type(v) is not int or not 1 <= v <= 5 for v in answers.values()):
        raise ValueError("Every answer must be a whole number from 1 to 5.")
    totals = {t: 0 for t in TYPES}
    for item in ITEMS:
        totals[item["type"]] += answers[item["id"]]
    percent = {t: round((totals[t] - 3) / 12 * 100) for t in TYPES}
    ranked = sorted(_ORDER, key=lambda t: (-totals[t], _ORDER.index(t)))
    tied = len({totals[t] for t in ranked[:3]}) < 3 or (
        totals[ranked[2]] == totals[ranked[3]])
    return {"percent": percent, "raw": totals, "ranking": ranked,
            "code": "".join(ranked[:3]), "tie_broken_by_fixed_order": tied}
