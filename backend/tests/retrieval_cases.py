"""Realistic student/parent phrasings (colloquial, missing "ال", ه/ة and أ/ا variants, typos)
and the passage(s) that should be found for each. Used to measure and guard retrieval."""

CASES = [
    # pathway comparisons / subjects (S1 = subject table, BAC_PATH_* = pathway passages)
    ("ايه الفرق بين مسار هندسه ومسار اعمال", {"S1", "BAC_PATH_ENGINEERING", "BAC_PATH_BUSINESS"}),
    ("الفرق بين الطب والهندسة", {"S1", "BAC_PATH_MEDICINE", "BAC_PATH_ENGINEERING"}),
    ("قارنلي بين مسار طب ومسار ادبي", {"S1", "BAC_PATH_MEDICINE", "BAC_PATH_ARTS"}),
    ("مسار الطب ولا الهندسه احسن ليا", {"S1", "BAC_PATH_MEDICINE", "BAC_PATH_ENGINEERING"}),
    ("مواد مسار البيزنس", {"S1", "BAC_PATH_BUSINESS"}),
    ("هدرس ايه لو دخلت مسار الحاسبات", {"S1", "BAC_PATH_ENGINEERING"}),
    ("مواد مسار الفنون", {"S1", "BAC_PATH_ARTS"}),
    ("مسار الطب فيه رياضه؟", {"S1", "BAC_PATH_MEDICINE"}),
    ("هل في برمجه في مسار الهندسه", {"S1", "BAC_PATH_ENGINEERING"}),
    ("مسار الاداب بيدرس ايه", {"S1", "BAC_PATH_ARTS"}),
    # colleges
    ("مسار الطب يدخلني صيدله؟", {"BAC_COLLEGES_MEDICINE", "BAC_ELECTIVE_COLLEGE"}),
    ("كليات مسار الاعمال", {"BAC_COLLEGES_BUSINESS"}),
    ("لو دخلت مسار الهندسه اقدر ادخل حاسبات ومعلومات", {"BAC_COLLEGES_ENGINEERING", "BAC_ELECTIVE_COLLEGE"}),
    ("مسار الاداب بيدخل كليه ايه", {"BAC_COLLEGES_ARTS"}),
    ("البكالوريا بتدخل الجامعه عادي؟", {"BAC_COORDINATION", "BAC_SYSTEM_OVERVIEW"}),
    # grades / subjects per year
    ("مواد اولى ثانوي", {"BAC_GRADE1"}),
    ("بندرس ايه في تانيه ثانوي بكالوريا", {"BAC_GRADE2", "BAC_GRADE2_TABLE"}),
    ("مواد تالته ثانوي", {"BAC_GRADE3", "BAC_GRADE3_TABLE"}),
    ("كام حصه عربي في تانيه", {"BAC_GRADE2_TABLE"}),
    ("الالعاب الرياضيه بتتحسب في المجموع؟", {"BAC_GRADE1_ACTIVITIES", "BAC_GRADE1"}),
    ("الدين بيدخل المجموع", {"BAC_RELIGION"}),
    # system / totals / passing
    ("يعني ايه بكالوريا مصريه", {"BAC_SYSTEM_OVERVIEW"}),
    ("البكالوريا بفلوس ولا ببلاش", {"BAC_SYSTEM_OVERVIEW", "BAC_FEES"}),
    ("المجموع من كام", {"BAC_TOTAL_600"}),
    ("درجه النجاح كام", {"BAC_PASS_MARK", "BAC_PASS_MARK_GRADE1"}),
    ("لازم اجيب كام عشان انجح", {"BAC_PASS_MARK", "BAC_PASS_MARK_GRADE1"}),
    # exams / fees / chances
    ("امتحانات البكالوريا امتى", {"BAC_EXAMS"}),
    ("الامتحان بفلوس؟", {"BAC_FEES", "BAC_FEES_REPORT", "BAC_FEES_CAP"}),
    ("الفرصه التانيه بكام", {"BAC_FEES", "BAC_FEES_REPORT"}),
    ("شكل الامتحان ايه", {"BAC_EXAM_FORMAT"}),
    ("الامتحان مقالي ولا اختيارات", {"BAC_EXAM_FORMAT"}),
    ("شرط ال 60 في الميه", {"BAC_ASSESSMENT_60"}),
    ("لو عيت يوم الامتحان", {"BAC_MEDICAL_EXCUSE"}),
    # changing / transfer
    ("ينفع اغير المسار بعدين", {"BAC_TRACK_CHANGE"}),
    ("اقدر احول من ثانويه عامه لبكالوريا", {"BAC_NO_TRANSFER", "FAQ_TRANSFER"}),
    ("لو سقطت في تانيه ثانوي عام اروح بكالوريا", {"FAQ_TRANSFER", "BAC_NO_TRANSFER"}),
    # FAQs
    ("الثقافه الماليه بتتقيم ازاي", {"FAQ_FINANCE"}),
    ("اللغه التانيه ينفع اغيرها", {"FAQ_LANGUAGE"}),
    ("المرشد التعليمي بيقابلنا امتى", {"FAQ_GUIDANCE"}),
    ("امتحان المحاسبه بالعربي ولا انجليزي في مدارس اللغات", {"FAQ_ARABIC"}),
    ("الغياب في تانيه بكالوريا", {"FAQ_ATTENDANCE"}),
    ("مشروع تانيه ثانوي", {"FAQ_PROJECT"}),
    # special groups / schools
    ("طلاب الدمج بيختاروا مسار ازاي", {"BAC_INCLUSION_PATHS", "FAQ_PROJECT"}),
    ("انا طالب منازل ينفع بكالوريا", {"BAC_HOME_STUDENTS", "FAQ_FINANCE"}),
    ("البكالوريا موجوده في المدارس الخاصه", {"BAC_PRIVATE_SCHOOLS"}),
    ("انا معايا IGCSE ينفع ادخل بكالوريا", {"BAC_INTERNATIONAL_ADMISSION"}),
    ("الماده الاختياريه بتأثر على الكليه", {"BAC_ELECTIVE_COLLEGE"}),
    ("رسوم الفرصه الرابعه", {"BAC_FEES_REPORT"}),
    ("في حد اقصى للرسوم", {"BAC_FEES_CAP"}),
    ("عدد سنين البكالوريا كام", {"BAC_SYSTEM_OVERVIEW", "BAC_EXAMS"}),
]

# Off-topic or small talk: must find NO passage (the model then chats or says it has no source).
NEGATIVE = [
    "فين كوكب زحل؟", "مين كسب الماتش امبارح", "ارشحلي موبايل كويس", "الجو عامل ايه النهارده",
    "طب وانت عامل ايه", "فيه حد فني يصلح التكييف", "ازيك يا مساري", "شكرا ليك",
    "اعمل ايه عشان اذاكر كويس", "انا متوتر من الامتحانات",
]

# English interface: English questions must reach the Arabic reviewed passages.
ENGLISH = [
    ("What are the subjects of the Business pathway?", {"S1", "BAC_PATH_BUSINESS"}),
    ("Compare engineering and medicine", {"S1", "BAC_PATH_ENGINEERING", "BAC_PATH_MEDICINE"}),
    ("Is the Baccalaureate free?", {"BAC_SYSTEM_OVERVIEW"}),
    ("How is financial literacy assessed?", {"FAQ_FINANCE"}),
    ("What is the pass mark?", {"BAC_PASS_MARK", "BAC_PASS_MARK_GRADE1"}),
    ("Can I change my pathway later?", {"BAC_TRACK_CHANGE"}),
    ("Which colleges can the business pathway lead to?", {"BAC_COLLEGES_BUSINESS"}),
    ("When are the exams?", {"BAC_EXAMS"}),
]
ENGLISH_NEGATIVE = ["Where is planet Saturn?", "how are you?", "Recommend me a good phone"]
