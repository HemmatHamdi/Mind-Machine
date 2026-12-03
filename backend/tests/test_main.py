import json
import logging

import pytest
from fastapi.testclient import TestClient

from main import AI_UNAVAILABLE_MESSAGE, create_app


PRIVATE_MESSAGE = "private test input"
# Negative regression fixtures only: none of these settings is read at runtime.
RETIRED_SETTINGS = (
    "GROQ_API_KEY", "GROQ_MODEL", "GROQ_FREE_PLAN_CONFIRMED",
    "GROQ_TIMEOUT_SECONDS", "GROQ_MAX_COMPLETION_TOKENS",
    "GEMINI_MODEL", "GEMINI_TIMEOUT_SECONDS",
)


@pytest.fixture(autouse=True)
def configure(monkeypatch):
    for name in RETIRED_SETTINGS:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("CHAT_RATE_LIMIT_REQUESTS", "1000")
    monkeypatch.setenv("CHAT_RATE_LIMIT_WINDOW_SECONDS", "60")


def chat_client():
    client = TestClient(create_app())
    return client


@pytest.mark.parametrize("message", ["Explain the API", "  Explain the API  ", "اشرح معنى API", "x" * 4000])
def test_valid_chat_is_explicitly_unavailable_without_any_provider_key(message, caplog):
    with caplog.at_level(logging.INFO):
        response = chat_client().post("/chat", json={"message": message})
    assert response.status_code == 503
    assert response.json() == {"detail": AI_UNAVAILABLE_MESSAGE}
    assert "currently unavailable" in response.json()["detail"]
    assert "no AI service is configured" in response.json()["detail"]
    assert "reply" not in response.json()
    assert response.headers["cache-control"] == "no-store"
    assert "retry-after" not in response.headers
    assert message not in response.text + caplog.text


@pytest.mark.parametrize("legacy_present", [False, True])
def test_no_external_provider_is_contacted_even_with_leftover_settings(
    monkeypatch, no_outbound_network, legacy_present
):
    if legacy_present:
        for name in RETIRED_SETTINGS:
            monkeypatch.setenv(name, "synthetic-retired-setting-not-a-secret")
    client = chat_client()
    for _ in range(3):
        response = client.post("/chat", json={"message": PRIVATE_MESSAGE})
        assert response.status_code == 503
        assert response.json() == {"detail": AI_UNAVAILABLE_MESSAGE}
    assert no_outbound_network == []
    assert "synthetic-retired-setting" not in response.text


@pytest.mark.parametrize(
    "payload",
    [{}, {"message": ""}, {"message": "   "}, {"message": None},
     {"message": 123}, {"message": ["private"]}, {"message": "private-text-" * 400}],
)
def test_invalid_messages_are_rejected_without_echoing_input(payload):
    response = chat_client().post("/chat", json=payload)
    assert response.status_code == 422
    assert response.headers["cache-control"] == "no-store"
    assert "private" not in response.text
    for error in response.json()["detail"]:
        assert "input" not in error
        assert "ctx" not in error


def test_malformed_json_does_not_echo_input():
    response = chat_client().post(
        "/chat", content='{"message":"private', headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 422
    assert "private" not in response.text
    assert response.headers["cache-control"] == "no-store"


def test_openapi_preserves_request_contract_and_documents_unavailability():
    schema = TestClient(create_app()).get("/openapi.json").json()
    route = schema["paths"]["/chat"]["post"]
    request = schema["components"]["schemas"]["ChatRequest"]
    assert request["required"] == ["message"]
    assert request["properties"]["message"]["type"] == "string"
    assert request["properties"]["message"]["maxLength"] == 4000
    assert "security" not in route
    assert route["responses"]["503"]["description"] == AI_UNAVAILABLE_MESSAGE


def test_provider_failure_falls_back_without_leaking_details(caplog):
    class FailingGenerator:
        async def generate(self, *args, **kwargs):
            raise RuntimeError("synthetic api key and user prompt")

    client = TestClient(create_app(generator=FailingGenerator()))
    with caplog.at_level(logging.INFO):
        response = client.post("/chat", json={"message": PRIVATE_MESSAGE})
    assert response.status_code == 200
    assert response.json()["degraded"] is True
    assert "synthetic api key" not in response.text + caplog.text
    assert PRIVATE_MESSAGE not in response.text + caplog.text


class QuotaGenerator:
    """Behaves like Gemini when the free quota is used up."""
    async def generate(self, *args, **kwargs):
        from gemini_adapter import GeminiUnavailable
        raise GeminiUnavailable(429, "AI service quota reached. Try again later.")


@pytest.mark.parametrize(("payload", "expected"), [
    ({"message": "تقييم الثقافة المالية"}, "الثقافة المالية"),            # answered from the passage
    ({"message": "إنت عامل إيه؟"}, "أنا تمام"),                          # friendly small talk
    ({"message": "فين كوكب زحل؟"}, "مش عندي مصدر رسمي"),                 # honest no-source reply
    ({"message": "يعني إيه السؤال ده؟", "mode": "quiz_helper",
      "context": {"page": "quiz", "question_id": "INT1"}}, "السؤال رقم 1"),  # helper explanation
])
def test_quota_exhausted_still_answers_from_reviewed_sources(payload, expected):
    response = TestClient(create_app(generator=QuotaGenerator())).post("/chat", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert expected in body["reply"]
    assert body["degraded"] is True
    if payload["message"] == "تقييم الثقافة المالية":
        assert body["sources"] and body["sources"][0]["host"] == "maspero.eg"


def test_healthy_model_reply_is_not_marked_degraded():
    class OkGenerator:
        async def generate(self, *args, **kwargs):
            return "أهلًا بيك!"

    body = TestClient(create_app(generator=OkGenerator())).post(
        "/chat", json={"message": "إنت عامل إيه النهارده يا مساري؟"}).json()
    assert body == {"reply": "أهلًا بيك!", "sources": [], "degraded": False}


@pytest.mark.parametrize(("question", "expected"), [
    ("عرف نفسك", ["أنا مساري"]),
    ("مواد المسارات", ["الصف الثاني الثانوي", "الوقائع المصرية", "https://lawhub.info"]),
    ("إيه هي مواد البكالوريا؟", ["أي صف", "كل مسار"]),
    ("إيه هي مواد التخصص في كل مسار؟", ["الصف الثاني الثانوي", "الوقائع المصرية"]),
    ("وريني جدول مواد التخصص لكل مسار", ["الصف الثاني الثانوي", "الوقائع المصرية"]),
    ("مواد مسار الأعمال وكمان رشح موبايل", ["المحاسبة", "خارج نطاق"]),
    ("هدرس ايه في كلية حاسبات؟", ["الخطة الدراسية"]),
    ("مصادرك", ["lawhub.info", "maspero.eg"]),
    ("إزاي أساعد بنتي تختار مسار مناسب؟", ["مادتين", "المرشد"]),
])
def test_local_chat_works_without_provider(question, expected):
    client = chat_client()
    response = client.post("/chat", json={"message": question})
    assert response.status_code == 200
    assert all(text in response.text for text in expected)  # reply + structured sources


def test_health(monkeypatch):
    assert TestClient(create_app()).get("/health").json() == {"status": "ok"}


def test_offline_mode_takes_precedence_over_live_settings(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "synthetic")
    monkeypatch.setenv("GEMINI_EXECUTION_APPROVED", "true")
    monkeypatch.setenv("MASARI_OFFLINE_DEMO", "true")
    response = chat_client().post("/chat", json={"message": "تقييم الثقافة المالية"})
    assert "بدون ذكاء اصطناعي" in response.json()["reply"]
    assert "[FAQ_FINANCE]" not in response.json()["reply"]
    assert response.json()["sources"][0]["host"] == "maspero.eg"


@pytest.mark.parametrize(("approved", "free_plan"), [("false", "true"), ("true", "false")])
def test_disabled_execution_blocks_matched_question(monkeypatch, approved, free_plan):
    monkeypatch.setenv("GEMINI_API_KEY", "synthetic")
    monkeypatch.setenv("GEMINI_EXECUTION_APPROVED", approved)
    monkeypatch.setenv("GEMINI_FREE_PLAN_CONFIRMED", free_plan)
    response = chat_client().post("/chat", json={"message": "تقييم الثقافة المالية"})
    assert response.status_code == 503


class RecordingGenerator:
    """Fake model that records how it was called."""
    def __init__(self, reply="Hello!"):
        self.calls, self.reply = [], reply

    async def generate(self, *args, **kwargs):
        self.calls.append((args, kwargs))
        return self.reply


def test_english_interface_asks_the_model_for_english_and_skips_arabic_local_replies():
    gen = RecordingGenerator("The Business pathway has accounting or business administration.")
    body = TestClient(create_app(generator=gen)).post(
        "/chat", json={"message": "مواد مسار الأعمال", "lang": "en"}).json()
    assert body["reply"].startswith("The Business pathway")
    assert gen.calls[0][1]["lang"] == "en"


def test_simplify_mode_rewrites_without_retrieval_and_needs_the_model():
    gen = RecordingGenerator("كلام أبسط.")
    client = TestClient(create_app(generator=gen))
    body = client.post("/chat", json={"message": "رد طويل ومعقد", "mode": "simplify"}).json()
    assert body == {"reply": "كلام أبسط.", "sources": [], "degraded": False}
    assert gen.calls[0][1]["simplify"] is True
    no_model = TestClient(create_app()).post("/chat", json={"message": "رد", "mode": "simplify"})
    assert no_model.status_code == 503


def test_feedback_is_stored_anonymously(tmp_path, monkeypatch):
    import main as main_module
    log = tmp_path / "feedback.jsonl"
    monkeypatch.setattr(main_module, "FEEDBACK_LOG", log)
    client = TestClient(create_app())
    ok = client.post("/feedback", json={"kind": "reply", "rating": "down", "reason": "طويل", "reply": "نص الرد"})
    assert ok.status_code == 200 and ok.json() == {"ok": True}
    record = json.loads(log.read_text(encoding="utf-8").strip())
    assert record["rating"] == "down" and record["reason"] == "طويل" and "at" in record
    assert set(record) == {"at", "kind", "rating", "reason", "reply", "top", "lang"}   # no question text, no IDs
    assert client.post("/feedback", json={"kind": "other", "rating": "x"}).status_code == 422
    assert client.post("/feedback", json={"kind": "reply", "rating": "down", "reason": "x" * 501}).status_code == 422
