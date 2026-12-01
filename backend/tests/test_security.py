import logging
import math
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from main import AI_UNAVAILABLE_MESSAGE, create_app
from security import RATE_CONFIG_ERROR, ClientRateLimiter


PRIVATE_PROMPT = "private chat input for tests"


@pytest.fixture(autouse=True)
def configure(monkeypatch):
    monkeypatch.setenv("CHAT_RATE_LIMIT_REQUESTS", "2")
    monkeypatch.setenv("CHAT_RATE_LIMIT_WINDOW_SECONDS", "60")


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


def make_client(clock=None, **kwargs):
    return TestClient(create_app(**({"clock": clock} if clock else {})), **kwargs)


def send(client, **kwargs):
    return client.post("/chat", json={"message": PRIVATE_PROMPT}, **kwargs)


def test_chat_is_open_without_any_login(caplog):
    with caplog.at_level(logging.INFO):
        response = send(make_client())
    # No provider configured in tests, so the open request reaches the 503 path.
    assert response.status_code == 503
    assert response.json() == {"detail": AI_UNAVAILABLE_MESSAGE}
    assert response.headers["cache-control"] == "no-store"
    assert "www-authenticate" not in response.headers
    assert PRIVATE_PROMPT not in response.text + caplog.text


def test_local_answer_needs_no_login():
    response = make_client().post("/chat", json={"message": "عرف نفسك"})
    assert response.status_code == 200
    assert "أنا مساري" in response.json()["reply"]


def test_leftover_authorization_header_is_ignored():
    response = send(make_client(), headers={"Authorization": "Basic %%%"})
    assert response.status_code == 503


def test_malformed_json_is_rate_limited_before_parsing():
    client = make_client(Clock())
    for _ in range(2):
        response = client.post(
            "/chat", content='{"message":"private', headers={"Content-Type": "application/json"}
        )
        assert response.status_code == 422
        assert "private" not in response.text
    assert send(client).status_code == 429


def test_trailing_slash_cannot_bypass_limits():
    client = make_client(Clock())
    send(client)
    send(client)
    response = client.post("/chat/", json={"message": "hi"}, follow_redirects=False)
    assert response.status_code == 429


def test_proxy_root_path_cannot_bypass_limits():
    client = make_client(Clock(), root_path="/service")
    for _ in range(2):
        response = client.post("/service/chat", json={"message": "test question"})
        assert response.status_code == 503
    limited = client.post("/service/chat", json={"message": "test question"})
    assert limited.status_code == 429
    assert limited.headers["retry-after"] == "60"


def test_sliding_window_limit_retry_after_and_exact_expiry():
    clock = Clock()
    client = make_client(clock)
    assert send(client).status_code == 503
    clock.now += 10
    assert send(client).status_code == 503
    clock.now += 30.25
    response = send(client)
    assert response.status_code == 429
    assert response.headers["retry-after"] == str(math.ceil(19.75))
    clock.now = 1060.0
    assert send(client).status_code == 503
    assert send(client).status_code == 429
    clock.now = 1070.0
    assert send(client).status_code == 503


def test_spoofed_headers_cannot_reset_the_limit():
    client = make_client(Clock())
    assert send(client).status_code == 503
    assert send(client).status_code == 503
    response = send(client, headers={"X-User-ID": "bob", "X-Forwarded-For": "1.2.3.4"})
    assert response.status_code == 429


def test_different_clients_have_independent_limits():
    limiter = ClientRateLimiter(1, 60, Clock())
    limiter.check("10.0.0.1")
    limiter.check("10.0.0.2")
    with pytest.raises(HTTPException) as exc:
        limiter.check("10.0.0.1")
    assert exc.value.status_code == 429


def test_invalid_input_counts_toward_the_limit():
    client = make_client(Clock())
    assert client.post("/chat", json={"message": " "}).status_code == 422
    assert send(client).status_code == 503
    response = send(client)
    assert response.status_code == 429
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["retry-after"] == "60"


def test_limit_is_shared_across_connections_from_the_same_client():
    app = create_app(clock=Clock())
    first, second = TestClient(app), TestClient(app)
    assert send(first).status_code == 503
    assert send(second).status_code == 503
    assert send(first).status_code == 429


def test_limiter_reservations_are_atomic_under_concurrency():
    limiter = ClientRateLimiter(3, 60, Clock())

    def check(_):
        try:
            limiter.check("10.0.0.1")
            return 200
        except HTTPException as exc:
            assert exc.headers["Retry-After"] == "60"
            return exc.status_code

    with ThreadPoolExecutor(max_workers=10) as pool:
        statuses = list(pool.map(check, range(30)))
    assert statuses.count(200) == 3
    assert statuses.count(429) == 27


@pytest.mark.parametrize(
    "name,value",
    [
        ("CHAT_RATE_LIMIT_REQUESTS", "0"),
        ("CHAT_RATE_LIMIT_REQUESTS", "-1"),
        ("CHAT_RATE_LIMIT_REQUESTS", "10001"),
        ("CHAT_RATE_LIMIT_REQUESTS", "bad"),
        ("CHAT_RATE_LIMIT_WINDOW_SECONDS", "0"),
        ("CHAT_RATE_LIMIT_WINDOW_SECONDS", "86401"),
        ("CHAT_RATE_LIMIT_WINDOW_SECONDS", "0.5"),
    ],
)
def test_invalid_rate_config_fails_closed(monkeypatch, name, value):
    monkeypatch.setenv(name, value)
    response = send(make_client())
    assert response.status_code == 503
    assert response.json()["detail"] == RATE_CONFIG_ERROR


def test_openapi_has_no_auth_scheme():
    schema = make_client().get("/openapi.json").json()
    assert "securitySchemes" not in schema.get("components", {})
    assert "security" not in schema["paths"]["/chat"]["post"]
