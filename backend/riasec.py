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


def score(answers: dict[str, int], *, skipped: list[str] | None = None,
          priority: str | None = None) -> dict:
    """Score answered items and exclude explicit skips from each area's average.

    A selected priority doubles its normalized value for ranking only.
    """
    ids = {item["id"] for item in ITEMS}
    unknown = set(answers) - ids
    skipped_ids = set(skipped or [])
    if not skipped_ids <= ids or skipped_ids & answers.keys() or len(skipped_ids) != len(skipped or []):
        raise ValueError("Skipped items must be unique, known and unanswered.")
    if priority is not None and priority not in TYPES:
        raise ValueError("Unknown interest priority.")
    missing = ids - set(answers) - skipped_ids
    if unknown:
        raise ValueError("Unknown item: " + ", ".join(sorted(unknown)))
    if missing:
        raise ValueError("Missing answers for: " + ", ".join(sorted(missing)))
    if any(type(v) is not int or not 1 <= v <= 5 for v in answers.values()):
        raise ValueError("Every answer must be a whole number from 1 to 5.")
    totals = {t: 0 for t in TYPES}
    counts = dict.fromkeys(TYPES, 0)
    for item in ITEMS:
        if item["id"] in answers:
            totals[item["type"]] += answers[item["id"]]
            counts[item["type"]] += 1
    averages = {t: (totals[t] - counts[t]) / counts[t] for t in TYPES if counts[t]}
    if len(averages) < 3:
        raise ValueError("Answer questions from at least three interest areas.")
    if priority is not None and priority not in averages:
        raise ValueError("The priority needs at least one answer in that interest area.")
    weighted = {t: v * (2 if t == priority else 1) for t, v in averages.items()}
    ranked = sorted(weighted, key=lambda t: (-weighted[t], _ORDER.index(t)))
    tied = len({weighted[t] for t in ranked[:3]}) < 3 or (
        len(ranked) > 3 and weighted[ranked[2]] == weighted[ranked[3]])
    return {"percent": {t: round(v * 25) for t, v in averages.items()},
            "raw": totals, "ranking": ranked, "code": "".join(ranked[:3]),
            "tie_broken_by_fixed_order": tied, "answered": len(answers),
            "skipped": len(skipped_ids), "priority": priority}
