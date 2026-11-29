"""Small deterministic replies that do not need model inference."""

import re

from knowledge import KnowledgeBase, NO_EVIDENCE_REPLY, cited_reply, tokens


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


def counselor_question_reply(message: str, knowledge: KnowledgeBase) -> str | None:
    words = tokens(message)
    asks_for_questions = any(
        word.startswith(("اسال", "اسيل", "اسئل")) for word in words
    )
    mentions_counselor = any("مرشد" in word for word in words)
    mentions_choice = any(
        word.startswith(("اختار", "اختيار")) or "مسار" in word
        for word in words
    )
    if not (asks_for_questions and mentions_counselor and mentions_choice):
        return None

    guidance = next(
        (passage for passage in knowledge.passages if passage["id"] == "FAQ_GUIDANCE"),
        None,
    )
    if guidance is None:
        return NO_EVIDENCE_REPLY

    has_drawing = any("رسم" in word or "تصميم" in word for word in words)
    has_models = any("مجسم" in word for word in words)
    if has_drawing and has_models:
        interest = "الرسم وبناء المجسمات"
    elif has_drawing:
        interest = "الرسم والتصميم"
    elif has_models:
        interest = "بناء المجسمات"
    else:
        interest = "اهتماماتي"

    reply = (
        "دي ٣ أسئلة تساعدك تختار بنفسك، مش ترشيح مني لمسار:\n"
        f"1. إيه المواد أو المشروعات في كل مسار اللي أقدر أستخدم فيها {interest}؟\n"
        "2. ممكن تديني مثالًا عمليًا من كل مسار عشان أقارن نوع الأنشطة؟\n"
        "3. إزاي أقارن بين المواد اللي هدرسها واهتماماتي قبل ما أختار؟\n\n"
        "تقرير ماسبيرو يذكر أن المرشد يساعد طلاب أولى ثانوي على فهم المسارات "
        "والاختيار [FAQ_GUIDANCE]."
    )
    return cited_reply(reply, [guidance])


def deterministic_reply(message: str, knowledge: KnowledgeBase) -> str | None:
    return (
        introduction_reply(message)
        or clarify_computing_scope(message)
        or counselor_question_reply(message, knowledge)
    )


def pathway_choice_response(
    message: str, history: list[dict[str, str]] | None = None
) -> dict | None:
    current = _normalize_arabic(message)
    context = _normalize_arabic(" ".join(
        [message]
        + [
            turn["text"]
            for turn in (history or [])[-4:]
            if turn.get("role") in {"user", "assistant"}
        ]
    ))
    asks_to_choose = re.search(
        r"(?:اختار(?:لي)?|اختيار)\s+(?:مسار|المسار)|"
        r"(?:اي|انهي)\s+(?:مسار|المسار)\s+(?:اختار|يناسب|مناسب)|"
        r"(?:مسار|المسار)\s+(?:المناسب|الانسب)\s+(?:لي|ليا|لنفسي)|"
        r"(?:ترشيح|رشح|تنصحني|ترشحني).{0,20}(?:مسار|المسار)|"
        r"محتار.{0,30}(?:مسار|المسار)|"
        r"(?:choose|recommend).{0,24}(?:path|track)|"
        r"(?:which path|which one).{0,24}(?:choose|recommend|fit|suit)",
        current,
    )
    asks_for_counselor_questions = (
        re.search(r"مرشد|مستشار", current)
        and re.search(r"اسئل|اسال|سؤال", current)
    )
    mentions_pathway = re.search(
        r"مسار|مسارات|البكالوريا|pathway|track",
        context,
    )
    if not asks_to_choose or not mentions_pathway or asks_for_counselor_questions:
        return None

    return {
        "reply": (
            "فاهم إن اختيار المسار قرار مهم. أقدر أساعدك تفكر فيه، لكن مش هختار "
            "المسار بدلًا منك. قدامك طريقين: ترجع لمرشد المدرسة للمعلومات الرسمية، "
            "أو تستكشف اهتماماتك بأسئلة قصيرة؛ النتيجة هتكون وصفًا للاهتمامات، "
            "مش ترشيحًا لمسار."
        ),
        "actions": [
            {
                "id": "school_counselor",
                "label": "أرجع للمرشد المدرسي",
                "description": "للتفاصيل الرسمية ومناقشة ظروفك مع شخص يعرف نظام مدرستك.",
            },
            {
                "id": "explore_interests",
                "label": "أستكشف اهتماماتي",
                "description": "18 سؤالًا تساعدك تفكر في اهتماماتك، من غير اختيار مسار لك.",
            },
        ],
    }
