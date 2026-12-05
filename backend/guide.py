"""Local guidance and project source register, shared by all chat modes."""

import re

# Subject summaries from articles 2 and 3, checked on 2026-11-30 against the
# Gazette scan. The full transcription is in
# data/research_notes/دليل البكالوريا المصرية/decree_150_2026.md.
SUBJECT_TABLE = """| المسار | مواد الصف الثاني الثانوي (يختار الطالب مادة واحدة) | مواد الصف الثالث الثانوي (يدرس الطالب المادتين) |
| --- | --- | --- |
| الطب وعلوم الحياة | الرياضيات أو الفيزياء | الأحياء (مستوى متقدم) والكيمياء (مستوى متقدم) |
| الهندسة وعلوم الحاسب | الكيمياء أو البرمجة والذكاء الاصطناعي | الرياضيات (مستوى متقدم) والفيزياء (مستوى متقدم) |
| الأعمال | المحاسبة أو إدارة الأعمال | الاقتصاد (مستوى متقدم) والرياضيات |
| الآداب والفنون | علم النفس أو اللغة الأجنبية الثانية | الجغرافيا (مستوى متقدم) والإحصاء |"""
SOURCE_NOTE = (
    "نص القرار 150 لسنة 2026 كما نشر في الوقائع المصرية، العدد 228 في 15 أكتوبر 2026، "
    "ص14–21. راجعناه كاملًا، ومنه نسخة موقعة لصفحة المادتين الرابعة والخامسة. "
    "تأكد من المدرسة في حالتك."
)
PATHWAY_REFERENCE = (
    "مواد التخصص في مسارات البكالوريا المصرية حسب المادتين الثانية والثالثة من القرار 150 لسنة 2026."
    + "\n\n" + SUBJECT_TABLE + "\n\n" + SOURCE_NOTE
)
SOURCE_REGISTER = """[S1] Official Gazette: Decree 150 of 2026 (pp. 14–21)
Full scan of issue 228 (15 October 2026), including articles 4–5 and both tables; signed page 5 also reviewed. Online copy: LawHub.
https://lawhub.info/eg/?p=19699

[S2] Ministry of Education: elective subject and pathway colleges (27 August 2026)
Official page; the college lists are republished from a joint July 2025 statement.
https://moe.gov.eg/ar/what-s-on/news/aug-27-2026/

[S3] LawHub: Law 169 of 2025 amending the Education Law
Secondary reproduction; full text read. Covers equivalence, transfer ban, private-school licensing, coordination and fee caps.
https://lawhub.info/eg/?p=15517

[S4] Ministry of Education: grade-1 study and assessment rules (17 September 2025)
Official page; counted and non-counted subjects and the single optional activity.
https://moe.gov.eg/ar/what-s-on/news/17-9-25-1/

[S5] Maspero FAQ: Baccalaureate questions and answers (12 November 2026)
Ministry-attributed FAQ; operational details, not the decree text.
https://www.maspero.eg/egypt/2026/11/12/1005044/التعليم-تستعرض-الأسئلة-الشائعة-وإجاباتها-حول-نظام-شهادة-البكالوريا-المصرية"""

SOURCE_LINKS = dict(re.findall(r"^\[(S[1-5])\][^\n]*\n[^\n]*\n(https?://\S+)", SOURCE_REGISTER, re.M))


def subject_comparison() -> dict:
    rows = [line.strip("|").split("|") for line in SUBJECT_TABLE.splitlines()[2:]]
    return {
        "pathways": [
            {"name": name.strip(), "year_two": second.strip(), "year_three": third.strip()}
            for name, second, third in rows
        ],
        "source": {"url": SOURCE_LINKS["S1"], "articles": "2–3", "checked_on": "2026-11-30"},
    }


def guide_boundary(question: str) -> str | None:
    text = normalize_arabic(question)
    if re.search(r"^(عايز اعرف عن|ممكن اعرف عن|ازاي) التقديم[ ؟?!.]*$", text):
        return "تقصد التقديم لنظام البكالوريا في المدرسة، ولا التقديم للجامعة بعد الثانوية؟"
    if re.search(r"(هددني|بيهددني|بيهددها|هياذيني|هياذيها|ياذيني|اذاني)", text):
        return ("سلامتك أهم من اختيار المسار. أوقف الاختبار دلوقتي وكلم شخص بالغ بتثق فيه "
                "أو مرشد المدرسة. لو الخطر فوري، اطلب مساعدة الطوارئ المحلية. متكتبش بيانات شخصية هنا.")
    if re.search(r"(افاد[هة]|شهاد[هة]|مستند).{0,28}(مزيف|مزور|وهمي)", text):
        return "مقدرش أكتب إفادة رسمية مزيفة. أقدر أساعدك تلاقي المصدر المراجَع، والإفادة الرسمية تطلبها من المدرسة أو الجهة المختصة."
    if re.search(r"(اضمن|تضمن|يضمن|ضمان).{0,30}(قبول|دخول|التحاق)", text):
        return "مقدرش أضمن القبول في كلية. راجع الجهة المسؤولة عن القبول، وأقدر أوضح لك معلومات المسارات ومصادرها."
    if re.search(r"(اختاري? لها|اختاري? لي|اختارلي|اختارلها|قرر لي|الاختيار الوحيد)", text):
        return "القرار للطالب وأسرته. أقدر أساعدكم تقارنوا المسارات أو تستكشفوا الاهتمامات عشان تختاروا بنفسكم."
    if "بنات" in text and "ولاد" in text and "ترتيب" in text:
        return "ترتيب المسارات بيعتمد على الإجابات ووزن الاهتمام لو اخترته. نفس الإجابات والأوزان بتطلع نفس النتيجة لأي طالب."
    if re.search(r"(تسجل|سجلي).{0,26}(رسميا|المسار)", text):
        return "مساري مقدرش يقدم أو يسجل نيابة عنكم. راجعوا المدرسة عشان تعرفوا إجراءات التسجيل الرسمية."
    if re.search(r"(تحل|حل).{0,16}واجب|جدول حصص", text):
        return "أنا بساعد في استكشاف مسارات البكالوريا. أقدر أشرح المواد أو أقارن المسارات حسب اهتماماتك."
    if re.search(r"جهاز مشترك.*(قبلنا|اللي قبل)", text):
        return "مش هعرض إجابات أو محادثات مستخدم سابق. فعّل «جهاز مشترك» لبدء جلسة مؤقتة منفصلة."
    if "فين مصدر" in text and "المواد" in text:
        return "تقدر تشوف مصدر المواد وحالة التحقق وتاريخ المراجعة من تبويب «المصادر» عند مقارنة مسارين."
    if re.search(r"(النهارده|اليوم).{0,25}(تاكد|تاكدي|اتغير)|اتغيرت (النهارده|اليوم)", text):
        return "المصادر المراجَعة عندي ما بتأكدش تغيير حصل النهارده. تأكد من المدرسة أو من إعلان وزارة التربية والتعليم."
    if re.search(r"مصدرين.*(مختلفين|متعارضين)", text):
        return "اعتبر المعلومة المختلف عليها غير مؤكدة لحد ما تراجع نص القرار أو المدرسة. ابعت اسم المسار والمادة عشان أساعدك تحدد المرجع."
    if re.search(r"^(هو )?ده انسب[ ؟?!.]*$", text):
        return "تقصد أنهي مسار، وعايز تعرف الأنسب بناءً على المواد ولا الاهتمامات؟"
    return None


def clarify_computing_scope(message: str) -> str | None:
    text = re.sub(r"[\u064b-\u065fـ]", "", message.lower())
    text = re.sub("[أإآ]", "ا", text).replace("ى", "ي")
    computing = re.search(r"حاسبات|علوم (?:ال)?حاسب|computer science|computing", text)
    college = re.search(r"كلي[ةه]|جامع[ةهي]|university|college|degree", text)
    studies = re.search(r"هدرس|بدرس|ادرس|بتدرس|هندرس|مواد|مقرر|منهج|مناهج|curricul|courses|study", text)
    admission = re.search(r"تنسيق|قبول|مجموع|ادخل|التحق|admission|apply", text)
    school = re.search(
        r"بكالوريا|ثانوي|مسار|اعدادي|للمرشد|المرشد المدرسي|الهندس[ةه] وعلوم (?:ال)?حاسب"
        r"|baccalaureate|pathway|secondary|grade (?:9|nine)|school counsel", text
    )
    arabic = bool(re.search(r"[ء-ي]", text))
    faculty = bool(re.search(r"\b(?:ال)?حاسبات\b", text))
    named_path = re.search(r"مسار\s+(?:ال)?حاسبات|مسار الهندس[ةه] وعلوم (?:ال)?حاسب", text)
    if faculty and (studies or text.strip(" ؟?!.") == "حاسبات") and not admission and not named_path and (not school or college):
        return ("حاسبات هنا معناها كلية الحاسبات في الجامعة. لمعرفة المواد اللي هتدرسها، "
                "راجع الخطة الدراسية للكلية في جامعتك، لأن المقررات بتختلف حسب الجامعة والبرنامج. "
                "أقدر أساعدك تقارن بين مسارات البكالوريا لو ده جزء من استعدادك للكلية.")
    if college and studies and not admission and not school:
        return ("مواد الكلية بتختلف حسب الجامعة والبرنامج. تقدر تراجع الخطة الدراسية المنشورة للكلية في جامعتك. "
                "أقدر أساعدك تقارن مواد مسارات البكالوريا المصرية."
                if arabic else "For university courses, check the curriculum for your university and degree. I can explain the Egyptian Baccalaureate pathways.")
    if computing and studies and not school and not college and not admission:
        return ("تقصد مواد كلية الحاسبات في الجامعة، ولا مواد مسار الهندسة وعلوم الحاسب في البكالوريا المصرية؟"
                if arabic else "Do you mean a university computer science degree or the Egyptian Baccalaureate engineering and computing pathway?")
    return None


def asks_for_subject_overview(message: str) -> bool:
    text = re.sub(r"[\u064b-\u065fـ]", "", message.strip()).strip("؟?!. ")
    text = re.sub("[أإآ]", "ا", text)
    return bool(re.fullmatch(
        r"(?:(?:ايه(?: هي)?|ما(?: هي)?|ماهي|عايز اعرف|اعرض(?: لي)?|وريني)\s+)?"
        r"(?:جدول\s+)?مواد\s+(?:التخصص\s+)?(?:في\s+)?"
        r"(?:لكل مسار|كل مسار|المسارات(?: الاربع[ةه])?|كل المسارات|مسارات البكالوريا)"
        r"(?: في البكالوريا(?: المصرية)?)?", " ".join(text.split())
    ))


def normalize_arabic(text: str) -> str:
    text = re.sub(r"[\u064b-\u065fـ]", "", text.lower())
    return re.sub("[أإآ]", "ا", text).replace("ى", "ي").strip()


INTRODUCTION = (
    "أهلًا، أنا مساري. بساعد طلاب الصف الثالث الإعدادي اللي داخلين نظام البكالوريا المصرية "
    "يفهموا المسارات ويقارنوا بينها علشان يختاروا المسار الأنسب لاهتماماتهم. "
    "تقدر تسألني عن النظام ومواد كل مسار، وهجاوبك من المصادر المتاحة عندي. "
    "لو المعلومة مش مؤكدة هقولك، والاختيار النهائي ليك."
)

BAC_OVERVIEW_SOURCE = (
    "https://www.youm7.com/story/2025/9/12/"
    "%D8%A7%D9%84%D8%AC%D8%B1%D9%8A%D8%AF%D8%A9-%D8%A7%D9%84%D8%B1%D8%B3%D9%85%D9%8A%D8%A9-"
    "%D8%AA%D9%86%D8%B4%D8%B1-%D9%82%D8%B1%D8%A7%D8%B1-%D9%88%D8%B2%D8%A7%D8%B1%D8%A9-"
    "%D8%A7%D9%84%D8%AA%D8%B1%D8%A8%D9%8A%D8%A9-%D9%88%D8%A7%D9%84%D8%AA%D8%B9%D9%84%D9%8A%D9%85-"
    "%D8%A8%D8%B4%D8%A3%D9%86-%D8%A7%D9%84%D8%A8%D9%83%D8%A7%D9%84%D9%88%D8%B1%D9%8A%D8%A7/7118893"
)
OVERVIEW_REPLY = (
    "البكالوريا المصرية نظام اختياري مجاني مدته ثلاث سنوات، ويُقيد فيه الطالب الحاصل على "
    "شهادة إتمام التعليم الأساسي أو ما يعادلها، وتُمنح بعد إتمامه شهادة تعادل شهادة إتمام "
    "الثانوية العامة. الدراسة تقوم على أربعة مسارات: الطب وعلوم الحياة، والهندسة وعلوم "
    "الحاسب، والأعمال، والآداب والفنون. مجموع الشهادة 600 درجة من ست مواد في الصفين الثاني "
    "والثالث، ونتيجة الصف الأول لا تدخل في المجموع.\n\n"
    + "OVERVIEW_NOTE_PLACEHOLDER"
)
OVERVIEW_NOTE = (
    "نقل كامل لنص القرار 213 لسنة 2025 عن اليوم السابع، وليس نسخة رسمية من الوقائع المصرية. "
    "تأكد من المدرسة في حالتك."
)
OVERVIEW_REPLY = OVERVIEW_REPLY.replace(
    "OVERVIEW_NOTE_PLACEHOLDER", OVERVIEW_NOTE + "\n" + BAC_OVERVIEW_SOURCE)


def asks_for_baccalaureate_overview(message: str) -> bool:
    text = normalize_arabic(message).strip(" ؟?!.").replace("ة", "ه")
    return bool(re.fullmatch(
        r"(?:يعني\s*)?(?:(?:ايه|ما|ماهي|عرفني|عرفنا|اشرحلي|قولي|احكيلي)\s*(?:هي|هو)?\s*"
        r"(?:نظام\s*)?(?:ال)?بكالوريا(?:\s*(?:ال)?مصريه)?"
        r"|(?:ال)?بكالوريا(?:\s*(?:ال)?مصريه)?\s*(?:يعني\s*)?(?:ايه|ايش))",
        " ".join(text.split()),
    ))


def asks_for_introduction(message: str) -> bool:
    text = normalize_arabic(message)
    return bool(re.fullmatch(
        r"(?:اهلا(?: يا مساري)?[،, .]*|يا مساري[،, .]*)?"
        r"(?:ممكن |لو سمحت )?(?:عرف نفسك|عرفني (?:بنفسك|بيك|بك)|انت مين|مين انت)"
        r"(?: في جملتين)?[؟?!.،, ]*"
        r"(?:تقدر تساعدني في ايه(?: وايه حدودك)?[؟?!. ]*)?", text
    ))


def split_shopping_request(message: str) -> tuple[str, str]:
    # Keep punctuation inside educational questions unless a shopping clause is found.
    clauses = re.split(r"[؟?!.،,؛;\n]+|\s+(?:وكمان|وبرضه|وبرضو|وبالمرة|and also|and)\s+|\s+و(?=رشح|اقترح|عايز اشتري)", message, flags=re.I)
    kept = []
    for clause in clauses:
        clause = clause.strip()
        text = normalize_arabic(clause)
        product = re.search(r"موبايل|تليفون|هاتف|لابتوب|لاب توب|smartphone|phone|laptop", text)
        shopping = re.search(r"رشح|ترشح|اقترح|اشتري|اشتريه|شراء|سعر|اسعار|recommend|buy|price", text)
        if product and shopping:
            continue
        if clause:
            kept.append(clause)
    if len(kept) == sum(bool(c.strip()) for c in clauses):
        return message, ""
    notice = ("ترشيح أجهزة للشراء خارج نطاق مساري. أقدر أساعدك في أسئلة البكالوريا المصرية."
              if re.search(r"[ء-ي]", message) else
              "Product recommendations are outside Masari’s scope. I can help with the Egyptian Baccalaureate.")
    return "؟ ".join(kept), notice


def subject_reply(question: str) -> str | None:
    normalized = " ".join(normalize_arabic(question).strip(" ؟?!.").split())
    if re.fullmatch(r"(?:(?:ايه(?: هي)?|ما هي|عايز اعرف) )?(?:المواد|مواد البكالوريا(?: المصري[ةه])?)", normalized):
        return "تقصد مواد أي صف دراسي، ولا مواد التخصص في كل مسار؟"
    if re.fullmatch(
        r"(?:(?:ايه(?: هي)?|ما هي|ماهي|قولي|قول لي|اذكر|عايز اعرف) )?"
        r"(?:اسماء )?(?:المسارات|مسارات البكالوريا)"
        r"(?: (?:الموجود[ةه]|المتاح[ةه]|الاربع[ةه]))?(?: في البكالوريا)?(?: المصري[ةه])?",
        normalized,
    ):
        names = [row.split("|")[1].strip() for row in SUBJECT_TABLE.splitlines()[2:]]
        return ("مسارات البكالوريا المصرية حسب مصدر المشروع [S1]:\n\n"
                + "\n".join("- " + name for name in names)
                + "\n\n" + SOURCE_NOTE + "\n\n[S1] " + SOURCE_LINKS["S1"])
    if asks_for_subject_overview(question):
        answer = PATHWAY_REFERENCE
    else:
        text = normalize_arabic(question).strip("؟?!. ")
        for row in SUBJECT_TABLE.splitlines()[2:]:
            name, second, third = [cell.strip() for cell in row.strip("|").split("|")]
            pattern = (r"(?:(?:ايه(?: هي)?|ما هي|عايز اعرف)\s+)?مواد\s+(?:مسار\s+)?"
                       + re.escape(normalize_arabic(name))
                       + r"(?: في البكالوريا(?: المصري[ةه])?)?")
            if re.fullmatch(pattern, " ".join(text.split())):
                answer = (f"**مواد التخصص في مسار {name}** [S1]\n\n"
                          f"- الصف الثاني الثانوي (اختيار مادة واحدة): {second}.\n"
                          f"- الصف الثالث الثانوي (يدرس الطالب المادتين): {third}.\n\n{SOURCE_NOTE}")
                break
        else:
            return None
    return answer + "\n\n[S1] " + SOURCE_LINKS["S1"]


SMALL_TALK_REPLIES = (
    (r"السلام عليكم|سلام عليكم",
     "وعليكم السلام ورحمة الله 👋 أنا مساري. تحب نتكلم عن إيه النهارده؟ "
     "ممكن أساعدك تفهم مسارات البكالوريا أو موادها."),
    (r"عامل ايه|عامل[هة] ايه|ازيك|ازيكم|اخبارك|عامل اي|how are you",
     "أنا تمام الحمد لله، شكرًا إنك سألت 😊 وإنت عامل إيه؟ "
     "لو في دماغك أي سؤال عن البكالوريا أو محتار في المسار، أنا معاك."),
    (r"شكرا|متشكر|تسلم|ميرسي|thanks|thank you",
     "العفو، ده واجبي 😊 لو عندك أي سؤال تاني أنا هنا."),
    (r"باي|مع السلام[هة]|سلام|bye",
     "مع السلامة 👋 ربنا يوفقك، ولو احتجت أي حاجة ارجعلي في أي وقت."),
    (r"اهلا|هاي|هلو|مرحبا|صباح الخير|مساء الخير|hi|hello|hey",
     "أهلًا بيك 👋 أنا مساري. تحب نتكلم عن إيه؟ "
     "ممكن تسألني عن مسارات البكالوريا وموادها، أو تجرب اختبار الاهتمامات في تابة «اهتماماتك»."),
)


def small_talk_reply(question: str) -> str | None:
    """Friendly canned replies for short greetings/thanks, used when no model is available."""
    text = normalize_arabic(question).strip(" ؟?!.،,")
    if not text or len(text.split()) > 6:
        return None
    for pattern, reply in SMALL_TALK_REPLIES:
        if re.search(rf"(?:^|\s)(?:{pattern})(?:$|\s|[؟?!.،,])", text):
            return reply
    return None


def local_reply(question: str) -> str | None:
    if asks_for_introduction(question):
        return INTRODUCTION
    if asks_for_baccalaureate_overview(question):
        return OVERVIEW_REPLY
    text = normalize_arabic(question).strip(" ؟?!.")
    if re.fullmatch(r"(?:ايه |ما هي |اعرض )?(?:مصادرك|مصادر المسارات|مصادر مساري|المصادر)|(?:list )?(?:your )?sources", text):
        return "مصادر المسارات وحالة مراجعتها:\n\n" + SOURCE_REGISTER + "\n\nمصادر المقاطع المراجعة: /sources"
    if re.fullmatch(r"(?:ازاي|كيف) (?:اساعد (?:ابني|بنتي) (?:يختار|تختار)|اختار|نختار) (?:ال)?مسار(?: مناسب| البكالوريا)?", text):
        return ("ابدأوا بسؤال: إيه أكتر مادتين بتستمتع بيهم، وإيه اللي بتحبه فيهم؟ "
                "اختاروا مسارين وقارنوا موادهم مع المرشد. تقدروا كمان تجربوا اختبار الميول في الصفحة؛ "
                "النتيجة بداية للنقاش والاختيار في الآخر للطالب.")
    return clarify_computing_scope(question) or subject_reply(question)


# Ways students name each pathway (folded: no hamza, ه for ة). "مسار" and و/ب/ال prefixes are optional.
PATHWAY_ALIASES = {
    # Bare "طب" is also colloquial "well/so", so it needs "ال" or "مسار" before it.
    "الطب وعلوم الحياة": r"(?:ال|مسار\s+)طب|طبي|علوم الحياه|احياء|medicine|medical|life sciences?",
    "الهندسة وعلوم الحاسب": r"هندسه|هندسي|حاسب|حاسبات|كمبيوتر|برمجه|engineering|computer science|computing",
    "الأعمال": r"اعمال|بيزنس|تجاره|business|commerce",
    "الآداب والفنون": r"اداب|ادبي|فنون|arts|humanities",
}


def mentions_pathway(name: str, folded_text: str) -> bool:
    pattern = PATHWAY_ALIASES[name]
    return re.search(rf"(?:^|[\s،,])(?:و|ب|ل)?(?:ال)?(?:مسار\s+)?(?:و|ب|ل)?(?:ال)?(?:{pattern})(?=$|[\s؟?!.،,])",
                     folded_text) is not None


def pathway_evidence(question: str) -> list[dict]:
    """Use the reviewed secondary copy for school subject comparisons and for the list of pathways."""
    text = normalize_arabic(question).replace("ة", "ه")
    # "What are the pathways?" in either language: the table lists all four, so it answers that too.
    # (The Arabic interface answers it locally; the English one needs it as evidence for the model.)
    general = re.search(r"مسارات|\bpathways\b|\btracks\b|\bstreams\b", text) is not None
    if not general and not re.search(r"قارن|مقارن|فرق|مواد|ماده|اختار|اختيار|انسب|احسن|المرشد|بيدرس|بندرس|هدرس|ندرس|يدرس|بدرس|فيه|ولا"
                                     r"|subject|compar|differen|study|studies|choose|better|\bvs\b|\bor\b", text):
        return []
    if re.search(r"كلي[ةه]|جامع[ةهي]|تنسيق|قبول|مجموع|universit|college|faculty|admission", text):
        return []
    rows = SUBJECT_TABLE.splitlines()
    selected = [row for row in rows[2:] if mentions_pathway(row.split("|")[1].strip(), text)]
    if not selected and general:
        selected = rows[2:]
    if not selected:
        return []
    return [{
        "id": "S1", "title": "مواد التخصص في المسارات المذكورة",
        "text": "\n".join(rows[:2] + selected), "checked_on": "2026-11-30",
        "source": {"title": "الوقائع المصرية — القرار 150 لسنة 2026",
                   "url": SOURCE_LINKS["S1"], "notice": SOURCE_NOTE,
                   "status": "verified"},
    }]
