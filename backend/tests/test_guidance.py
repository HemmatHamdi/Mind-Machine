import asyncio

from gemini_adapter import GeminiAdapter
from guidance import INTRODUCTION, clarify_computing_scope, introduction_reply
from knowledge import NO_EVIDENCE_REPLY


def _forbidden_client(api_key):
    raise AssertionError("Deterministic guidance must not construct a Gemini client")


def test_introduction_is_deterministic_and_does_not_call_gemini():
    adapter = GeminiAdapter(api_key="synthetic-key", client_factory=_forbidden_client)

    assert introduction_reply("عرفني بنفسك") == INTRODUCTION
    assert asyncio.run(adapter.generate("عرفني بنفسك")) == INTRODUCTION


def test_ambiguous_computing_subjects_ask_which_system_the_user_means():
    adapter = GeminiAdapter(api_key="synthetic-key", client_factory=_forbidden_client)

    reply = clarify_computing_scope("ما مواد علوم الحاسب؟")
    assert "كلية الحاسبات" in reply
    assert "البكالوريا المصرية" in reply
    assert asyncio.run(adapter.generate("ما مواد علوم الحاسب؟")) == reply


def test_explicit_university_courses_are_not_treated_as_baccalaureate_rules():
    reply = clarify_computing_scope("ما مواد كلية الحاسبات في الجامعة؟")

    assert "تختلف حسب الجامعة والبرنامج" in reply
    assert clarify_computing_scope(
        "أنا في تانية ثانوي في مسار الهندسة وعلوم الحاسب. "
        "إيه اختياراتي في مادة التخصص؟ وبختار كام مادة؟"
    ) is None


def test_unrelated_questions_still_use_the_no_evidence_handover():
    adapter = GeminiAdapter(api_key="synthetic-key", client_factory=_forbidden_client)

    assert asyncio.run(adapter.generate("ما سعر الهاتف؟")) == NO_EVIDENCE_REPLY
