import pytest
from fastapi.testclient import TestClient

from main import create_app


class FakeGenerator:
    async def generate(self, message):
        return "رد تجريبي"


def client_for(monkeypatch, flag, host="127.0.0.1", limit="2"):
    monkeypatch.setenv("MASARI_DEMO_NO_LOGIN", flag)
    monkeypatch.setenv("CHAT_RATE_LIMIT_REQUESTS", limit)
    monkeypatch.setenv("CHAT_RATE_LIMIT_WINDOW_SECONDS", "60")
    monkeypatch.setenv("MASARI_OFFLINE_DEMO", "false")
    # Synthetic configuration; never load local credentials.
    monkeypatch.setenv("CHAT_AUTH_USERS", '{"test":"pbkdf2_sha256$600000$'
                       + "0" * 32 + "$" + "0" * 64 + '"}')
    app = create_app(generator=FakeGenerator(), clock=lambda: 1000.)

    @app.middleware("http")
    async def peer(request, call_next):
        request.scope["client"] = (host, 12345) if host is not None else None
        return await call_next(request)

    return TestClient(app)


@pytest.mark.parametrize("flag", ["", "false", "TRUE", " true", "true "])
def test_disabled_requires_login_and_reports_false(monkeypatch, flag):
    with client_for(monkeypatch, flag) as client:
        assert client.get("/config").json() == {"demo_no_login": False}
        assert client.post("/chat", json={"message": "سؤال تجريبي"}).status_code == 401


@pytest.mark.parametrize("host", ["127.0.0.1", "::1"])
def test_loopback_demo_shares_limit(monkeypatch, host):
    with client_for(monkeypatch, "true", host) as client:
        assert client.get("/config").json() == {"demo_no_login": True}
        for _ in range(2):
            response = client.post("/chat", json={"message": "سؤال تجريبي"})
            assert response.status_code == 200
            assert response.json() == {"reply": "رد تجريبي"}
            assert response.headers["cache-control"] == "no-store"
        response = client.post("/chat", json={"message": "سؤال تجريبي"})
        assert response.status_code == 429
        assert response.headers["retry-after"] == "60"


@pytest.mark.parametrize("host", ["192.0.2.1", "localhost", None])
def test_non_loopback_cannot_spoof_headers(monkeypatch, host):
    with client_for(monkeypatch, "true", host) as client:
        response = client.post("/chat", json={"message": "سؤال تجريبي"},
                               headers={"X-Forwarded-For": "127.0.0.1",
                                        "Forwarded": "for=127.0.0.1"})
        assert response.status_code == 401


def test_demo_invalid_limiter_fails_closed(monkeypatch):
    with client_for(monkeypatch, "true", limit="0") as client:
        assert client.post("/chat", json={"message": "سؤال تجريبي"}).status_code == 503


def test_demo_needs_no_user_configuration(monkeypatch):
    monkeypatch.setenv("MASARI_DEMO_NO_LOGIN", "true")
    monkeypatch.delenv("CHAT_AUTH_USERS", raising=False)
    monkeypatch.setenv("CHAT_RATE_LIMIT_REQUESTS", "2")
    app = create_app(generator=FakeGenerator())

    @app.middleware("http")
    async def peer(request, call_next):
        request.scope["client"] = ("127.0.0.1", 12345)
        return await call_next(request)

    with TestClient(app) as client:
        assert client.post("/chat", json={"message": "سؤال تجريبي"}).status_code == 200


def test_demo_validation_still_consumes_shared_limit(monkeypatch):
    with client_for(monkeypatch, "true") as client:
        response = client.post("/chat", json={"message": "PRIVATE" * 1000})
        assert response.status_code == 422
        assert "PRIVATE" not in response.text
        assert client.post("/chat", json={"message": "سؤال تجريبي"}).status_code == 200
        assert client.post("/chat", json={"message": "سؤال تجريبي"}).status_code == 429
