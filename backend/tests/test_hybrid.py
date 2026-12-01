import asyncio
import json
import threading
from types import SimpleNamespace

import numpy as np
import pytest
from fastapi.testclient import TestClient

from knowledge import KnowledgeBase, grade_clarification
from gemini_adapter import GeminiAdapter
from main import create_app
from security import hash_password


def corpus():
    return {"sources": {"s": {"status": "verified", "title": "Test",
                             "url": "https://example.invalid"}},
            "passages": [{"id": f"T{i}", "source_id": "s", "verified": True,
                          "title": title, "text": title, "checked_on": "2026-01-01",
                          "questions": []}
                         for i, title in enumerate(
                             ["alpha beta", "alpha gamma", "delta epsilon", "zeta eta"])]}


def test_full_rankings_and_rrf_fake_embedder():
    kb = KnowledgeBase(corpus(), mode="hybrid")
    kb._embedding_model_available = True
    kb._embedder = SimpleNamespace(encode_query=lambda q: np.array([1., 0.]))
    kb._embeddings_npz = {
        "embeddings": np.array([[.1, 0], [.9, 0], [.8, 0], [.7, 0]]),
        "passage_ids": ["T0", "T1", "T2", "T3"]}
    lexical = kb._bm25_ranked("alpha beta")
    assert len(lexical) == 4
    assert all(isinstance(score, float) for score, _ in lexical)
    # B: rank 2 + rank 1 beats A: rank 1 + rank 4.
    assert [p["id"] for p in kb.retrieve("alpha beta")] == ["T1", "T0", "T2"]


def test_missing_embeddings_falls_back(monkeypatch, tmp_path, caplog):
    monkeypatch.setattr("knowledge.KNOWLEDGE_PATH", tmp_path / "knowledge.json")
    kb = KnowledgeBase(corpus(), mode="hybrid")
    assert kb.retrieve("alpha beta") == kb.retrieve("alpha beta", mode="bm25")
    assert "cache missing" in caplog.text


def test_stale_hash_falls_back(monkeypatch, tmp_path, caplog):
    monkeypatch.setattr("knowledge.KNOWLEDGE_PATH", tmp_path / "knowledge.json")
    np.savez(tmp_path / "embeddings.npz", embeddings=np.ones((1, 2)),
             passage_ids=["T0"], unit_texts=["alpha"], corpus_hash="stale")
    kb = KnowledgeBase(corpus(), mode="hybrid")
    assert kb.retrieve("alpha beta") == kb.retrieve("alpha beta", mode="bm25")
    assert "hash mismatch" in caplog.text


@pytest.mark.parametrize("mode", ["bm25", "hybrid"])
@pytest.mark.parametrize("offline", [True, False])
def test_post_chat_uses_configured_mode(monkeypatch, mode, offline):
    monkeypatch.setenv("RETRIEVAL_MODE", mode)
    monkeypatch.setenv("MASARI_OFFLINE_DEMO", str(offline).lower())
    monkeypatch.setenv("CHAT_AUTH_USERS", json.dumps({"tester": hash_password("synthetic-test-only")}))
    kb = KnowledgeBase(corpus())
    calls = []
    main_thread = threading.get_ident()
    def retrieve(question, mode=None):
        calls.append((question, mode, threading.get_ident()))
        return kb.passages[:1]
    monkeypatch.setattr(kb, "retrieve", retrieve)
    fake = SimpleNamespace(interactions=SimpleNamespace(create=lambda **kw:
        SimpleNamespace(status="completed", output_text="answer [T0]")))
    adapter = GeminiAdapter(api_key="synthetic", client_factory=lambda _: fake, knowledge=kb)
    with TestClient(create_app(knowledge=kb, generator=adapter)) as client:
        response = client.post("/chat", json={"message": "alpha beta"}, auth=("tester", "synthetic-test-only"))
    assert response.status_code == 200
    assert calls[0][:2] == ("alpha beta", mode)
    assert "[T0]" in response.json()["reply"]


@pytest.mark.parametrize("rewritten", ["alpha beta", "", "x" * 301, RuntimeError()])
def test_rewrite_retrieval_only_and_silent_fallback(monkeypatch, rewritten):
    kb = KnowledgeBase(corpus())
    queries, inputs = [], []
    monkeypatch.setattr(kb, "chat_evidence", lambda q: queries.append(q) or kb.passages[:1])
    def create(**kw):
        inputs.append(json.loads(kw["input"]))
        if len(inputs) == 1:
            if isinstance(rewritten, Exception):
                raise rewritten
            return SimpleNamespace(status="completed", output_text=rewritten)
        return SimpleNamespace(status="completed", output_text="answer [T0]")
    adapter = GeminiAdapter(api_key="synthetic", knowledge=kb,
        client_factory=lambda _: SimpleNamespace(interactions=SimpleNamespace(create=create)))
    result = asyncio.run(adapter.generate("and then?", history=[{"role": "user", "text": "alpha"}]))
    assert queries == [rewritten if rewritten == "alpha beta" else "and then?"]
    assert inputs[-1]["question"] == "and then?"
    assert "[T0]" in result


@pytest.mark.parametrize("question", ["درجة النجاح كام", "حد النجاح إيه", "نسبة النجاح كام"])
def test_unspecified_grade_clarifies(question):
    reply = grade_clarification(question)
    assert "الصف" in reply and "أنهي" in reply
    assert "%" not in reply


def test_history_validation_does_not_echo(monkeypatch):
    monkeypatch.setenv("CHAT_AUTH_USERS", json.dumps({"tester": hash_password("synthetic-test-only")}))
    with TestClient(create_app(knowledge=KnowledgeBase(corpus()))) as client:
        for history in [[{"role": "user", "text": "PRIVATE" * 100}],
                        [{"role": "user", "text": "PRIVATE"}] * 4,
                        [{"role": "PRIVATE", "text": "PRIVATE"}]]:
            response = client.post("/chat", json={"message": "alpha", "history": history},
                                   auth=("tester", "synthetic-test-only"))
            assert response.status_code == 422
            assert "PRIVATE" not in response.text


def test_bm25_does_not_import_embeddings():
    import subprocess
    import sys
    result = subprocess.run([sys.executable, "-c",
        "import sys; sys.path.insert(0, 'backend'); from knowledge import KnowledgeBase; "
        "KnowledgeBase.load().retrieve('رسوم الامتحانات', mode='bm25'); "
        "assert 'embeddings' not in sys.modules; assert 'onnxruntime' not in sys.modules"],
        capture_output=True)
    assert result.returncode == 0, result.stderr.decode()


def test_query_embedding_is_off_event_loop():
    kb = KnowledgeBase(corpus(), mode="hybrid")
    threads = []
    kb._embedding_model_available = True
    kb._embedder = SimpleNamespace(encode_query=lambda q:
        threads.append(threading.get_ident()) or np.array([1., 0.]))
    kb._embeddings_npz = {"embeddings": np.ones((4, 2)),
                          "passage_ids": [p["id"] for p in kb.passages]}
    async def run():
        loop_thread = threading.get_ident()
        await kb.chat_evidence_async("alpha beta")
        assert threads and threads[0] != loop_thread
    asyncio.run(run())


def test_sample_questions_encode_their_actual_text(monkeypatch):
    import embeddings
    seen = []
    class Fake:
        def __init__(self, *args):
            pass
        def encode_passage(self, title, text):
            return np.ones(2)
        def encode_query(self, text):
            seen.append(text)
            return np.ones(2)
    monkeypatch.setattr(embeddings, "Embedder", Fake)
    data = corpus()
    data["passages"][0]["questions"] = ["actual sample"]
    vectors, texts, owners = embeddings.build_embeddings(KnowledgeBase(data))
    assert seen == ["actual sample"]
    assert texts[1] == "query: actual sample"
    assert owners[1] == "T0"


def test_missing_model_logs_and_falls_back(monkeypatch, tmp_path, caplog):
    import embeddings
    path = tmp_path / "knowledge.json"
    monkeypatch.setattr("knowledge.KNOWLEDGE_PATH", path)
    np.savez(tmp_path / "embeddings.npz", embeddings=np.ones((4, 2)),
             passage_ids=["T0", "T1", "T2", "T3"], unit_texts=["a"] * 4,
             corpus_hash=embeddings.compute_corpus_hash(path, path.with_name("baccalaureate.json")))
    monkeypatch.setattr(embeddings, "get_embedder", lambda: None)
    kb = KnowledgeBase(corpus(), mode="hybrid")
    assert kb.retrieve("alpha beta") == kb.retrieve("alpha beta", mode="bm25")
    assert "model unavailable" in caplog.text
