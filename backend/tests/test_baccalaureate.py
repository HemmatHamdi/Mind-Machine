"""Expanded Baccalaureate corpus: retrieval, attribution and record hygiene."""

import json

import pytest
from fastapi.testclient import TestClient

from knowledge import KNOWLEDGE_PATH, KnowledgeBase, cited_reply

BAC_PATH = KNOWLEDGE_PATH.with_name("baccalaureate.json")


def raw_corpus():
    return json.loads(BAC_PATH.read_text(encoding="utf-8"))


def test_expanded_corpus_loads_with_reviewed_attribution():
    kb = KnowledgeBase.load()
    ids = {passage["id"] for passage in kb.passages}
    assert {
        "BAC_SYSTEM_OVERVIEW", "BAC_GRADE1", "BAC_GRADE1_ACTIVITIES",
        "BAC_GRADE2", "BAC_GRADE2_TABLE", "BAC_GRADE3", "BAC_GRADE3_TABLE",
        "BAC_TOTAL_600", "BAC_EXAMS", "BAC_FEES", "BAC_FEES_CAP",
        "BAC_FEES_REPORT", "BAC_PASS_MARK", "BAC_PASS_MARK_GRADE1",
        "BAC_ASSESSMENT_60", "BAC_TRACK_CHANGE", "BAC_NO_TRANSFER",
        "BAC_COORDINATION", "BAC_ELECTIVE_COLLEGE",
        "BAC_INTERNATIONAL_ADMISSION", "BAC_INCLUSION_PATHS",
        "BAC_MEDICAL_EXCUSE", "BAC_HOME_STUDENTS", "BAC_PRIVATE_SCHOOLS",
        "BAC_EXAM_FORMAT", "BAC_RELIGION",
    } <= ids
    expanded = [passage for passage in kb.passages if passage["id"].startswith("BAC_")]
    assert len(expanded) == 34
    for passage in expanded:
        assert passage["verified"] is True
        assert passage["checked_on"] == "2026-11-30"
        assert passage["text"].strip()
        assert passage["source"]["status"] in {"verified", "reviewed_report"}
        assert passage["source"]["url"].startswith("https://")
        if passage["source"]["status"] == "reviewed_report":
            assert passage["source"]["notice"].strip()


def test_expanded_corpus_has_no_pending_or_unverified_records():
    corpus = raw_corpus()
    for source in corpus["sources"].values():
        assert source["status"] != "pending"
    for passage in corpus["passages"]:
        assert passage["verified"] is True
    # Pending records may exist in the original corpus, but must never be served.
    assert not any(passage["id"].startswith("PENDING")
                   for passage in KnowledgeBase.load().passages)


@pytest.mark.parametrize(("question", "passage_id"), [
    ("مواد أولى ثانوي بكالوريا", "BAC_GRADE1"),
    ("هل التربية الرياضية بتتحسب", "BAC_GRADE1_ACTIVITIES"),
    ("النشاط الاختياري في أولى ثانوي", "BAC_GRADE1_ACTIVITIES"),
    ("مواد تانية ثانوي بكالوريا", "BAC_GRADE2"),
    ("كام حصة اللغة العربية في تانية", "BAC_GRADE2_TABLE"),
    ("مواد تالتة ثانوي بكالوريا", "BAC_GRADE3"),
    ("درجات مواد تالتة ثانوي", "BAC_GRADE3_TABLE"),
    ("هل الدين بيتحسب في المجموع", "BAC_RELIGION"),
    ("المجموع من كام", "BAC_TOTAL_600"),
    ("مواعيد امتحانات البكالوريا", "BAC_EXAMS"),
    ("رسوم الفرصة الثانية", "BAC_FEES"),
    ("سقف الرسوم", "BAC_FEES_CAP"),
    ("هل في سقف للرسوم", "BAC_FEES_CAP"),
    ("رسوم الفرصة الثالثة", "BAC_FEES_REPORT"),
    ("درجة النجاح كام", "BAC_PASS_MARK"),
    ("درجة النجاح في أولى ثانوي", "BAC_PASS_MARK_GRADE1"),
    ("شرط الـ60%", "BAC_ASSESSMENT_60"),
    ("أغير المسار", "BAC_TRACK_CHANGE"),
    ("هل ينفع أحول من البكالوريا لثانوية عامة", "BAC_NO_TRANSFER"),
    ("هل في نسبة للبكالوريا في التنسيق", "BAC_COORDINATION"),
    ("هل اختيار المادة بيغير الكلية", "BAC_ELECTIVE_COLLEGE"),
    ("IGCSE بكالوريا", "BAC_INTERNATIONAL_ADMISSION"),
    ("طلاب الدمج في البكالوريا", "BAC_INCLUSION_PATHS"),
    ("غبت بعذر", "BAC_MEDICAL_EXCUSE"),
    ("طالب منازل بكالوريا", "BAC_HOME_STUDENTS"),
    ("مدارس خاصة بكالوريا", "BAC_PRIVATE_SCHOOLS"),
    ("شكل امتحان البكالوريا", "BAC_EXAM_FORMAT"),
    ("كليات مسار الطب", "BAC_COLLEGES_MEDICINE"),
    ("كليات مسار الهندسة", "BAC_COLLEGES_ENGINEERING"),
    ("كليات مسار الأعمال", "BAC_COLLEGES_BUSINESS"),
    ("كليات مسار الآداب", "BAC_COLLEGES_ARTS"),
])
def test_baccalaureate_topics_are_retrieved(question, passage_id):
    assert KnowledgeBase.load().retrieve(question)[0]["id"] == passage_id


@pytest.mark.parametrize("question", [
    "كيف يتم تقييم الثقافة المالية؟", "هل أقدر أغير اللغة الأجنبية الثانية؟",
    "متى لقاءات المرشد التعليمي في أولى ثانوي؟",
    "امتحان المحاسبة وإدارة الأعمال بالعربية",
    "نسبة الحضور والغياب في الصف الثاني", "مشروع الصف الثاني وتقييمه",
    "التحاق الراسب بالصف الثاني بالبكالوريا",
])
def test_new_aliases_do_not_hijack_maspero_faq(question):
    assert KnowledgeBase.load().retrieve(question)[0]["source_id"] == (
        "maspero_faq_2026_11_12")


def test_short_question_uses_exact_alias_only():
    kb = KnowledgeBase.load()
    assert kb.retrieve("هل البكالوريا مجانية")[0]["id"] == "BAC_SYSTEM_OVERVIEW"
    assert kb.retrieve("تنسيق البكالوريا")[0]["id"] == "BAC_COORDINATION"
    assert kb.retrieve("مجانية") == []


def test_local_overview_answer_is_source_backed():
    from guide import local_reply

    reply = local_reply("إيه هي البكالوريا")
    assert "نظام اختياري مجاني" in reply
    assert "600" in reply
    assert "youm7.com" in reply
    assert "وليس نسخة رسمية" in reply


@pytest.mark.parametrize("question", [
    "إيه هي البكالوريا", "هل البكالوريا مجانية", "البكالوريا كام سنة",
    "هل شهادة البكالوريا معترف بها", "مواد أولى ثانوي", "كام مادة في البكالوريا",
    "هل الدين بيتحسب", "مواعيد الامتحانات", "شكل الامتحان",
    "هل ينفع أحول للثانوية العامة", "تنسيق البكالوريا", "طالب منازل",
    "أختار رياضيات ولا فيزياء", "أختار كيمياء ولا برمجة",
])
def test_common_questions_have_local_or_retrieved_evidence(question):
    from guide import local_reply

    assert local_reply(question) or KnowledgeBase.load().retrieve(question)


def test_sources_endpoint_lists_expanded_passages_with_notices():
    from main import create_app

    rows = TestClient(create_app(knowledge=KnowledgeBase.load())).get(
        "/sources").json()["passages"]
    by_id = {row["id"]: row for row in rows}
    assert by_id["BAC_FEES"]["status"] == "verified"
    assert by_id["BAC_FEES"]["notice"] == ""
    assert by_id["BAC_FEES_CAP"]["status"] == "reviewed_report"
    assert "إعادة نشر ثانوية" in by_id["BAC_FEES_CAP"]["notice"]
    assert by_id["BAC_FEES_REPORT"]["status"] == "reviewed_report"
    assert "راجعنا التقرير" in by_id["BAC_FEES_REPORT"]["notice"]
    assert by_id["BAC_ELECTIVE_COLLEGE"]["status"] == "verified"
    assert by_id["BAC_ELECTIVE_COLLEGE"]["notice"] == ""


def test_cited_reply_prefixes_each_reviewed_report_notice():
    kb = KnowledgeBase.load()
    passages = kb.retrieve("رسوم الفرصة الثالثة")
    reply = cited_reply("رسوم إعادة الامتحان [BAC_FEES_REPORT]", passages)
    assert reply.startswith("تقرير صحفي")
    assert "وليس قرار الرسوم الأصلي" in reply
    assert "https://www.elaosboa.com/3037286/" in reply
    assert "آخر مراجعة للمقطع: 2026-11-30" in reply


def test_official_passage_has_no_report_notice():
    kb = KnowledgeBase.load()
    passages = kb.retrieve("هل اختيار المادة بيغير الكلية")
    reply = cited_reply("المادة الاختيارية لا تغير الكليات [BAC_ELECTIVE_COLLEGE]",
                        passages)
    assert reply.startswith("المادة الاختيارية")
    assert "https://moe.gov.eg/" in reply
