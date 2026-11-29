"""Small deterministic replies that do not need model inference."""

import re


INTRODUCTION = (
    "أهلًا، أنا مساري. أساعد الطلاب وأسرهم على فهم مسارات البكالوريا المصرية "
    "ومقارنة المعلومات المتاحة من المصادر. لو لم أجد معلومة موثوقة، سأوضح ذلك "
    "وأرشدك للمصدر الرسمي أو المرشد. القرار النهائي لك."
)


def _normalize_arabic(text: str) -> str:
    text = re.sub(r"[\u064b-\u065fـ]", "", text.lower())
    return re.sub("[أإآ]", "ا", text).replace("ى", "ي").strip()


def introduction_reply(message: str) -> str | None:
    text = _normalize_arabic(message)
    if re.fullmatch(
        r"(?:اهلا(?: يا مساري)?[،, .]*|يا مساري[،, .]*)?"
        r"(?:ممكن |لو سمحت )?(?:عرف نفسك|عرفني (?:بنفسك|بيك|بك)|انت مين|مين انت|من انت)"
        r"(?: في جملتين)?[؟?!.،, ]*"
        r"(?:تقدر تساعدني في ايه(?: وايه حدودك)?[؟?!. ]*)?",
        text,
    ):
        return INTRODUCTION
    return None


def clarify_computing_scope(message: str) -> str | None:
    text = _normalize_arabic(message)
    computing = re.search(
        r"حاسبات|علوم (?:ال)?حاسب|علوم كمبيوتر|computer science|computing",
        text,
    )
    college = re.search(r"كلي[ةه]|جامع[ةهي]|university|college|degree", text)
    studies = re.search(
        r"هدرس|بدرس|ادرس|بتدرس|هندرس|مواد|مقرر|منهج|مناهج|curricul|courses|study",
        text,
    )
    admission = re.search(r"تنسيق|قبول|مجموع|ادخل|التحق|admission|apply", text)
    school = re.search(
        r"بكالوريا|ثانوي|مسار|اعدادي|مدرسة|للمرشد|المرشد|"
        r"baccalaureate|pathway|secondary|school counsel",
        text,
    )

    if not computing or not studies or admission or school:
        return None
    if college:
        return (
            "مقررات كلية الحاسبات تختلف حسب الجامعة والبرنامج. راجع الخطة الدراسية "
            "الرسمية لجامعتك. ولو تقصد مسار البكالوريا، اذكر الصف واسم المسار."
        )
    return (
        "تقصد مواد كلية الحاسبات في الجامعة، أم مواد مسار الهندسة وعلوم الحاسب "
        "في البكالوريا المصرية؟"
    )
