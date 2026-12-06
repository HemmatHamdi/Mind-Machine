"""Result explanation (counsellor and student tests): same facts as the result page."""

import asyncio
import json
import math
from types import SimpleNamespace

from fastapi.testclient import TestClient

from explain import build_facts, fallback_text, page_percent, pathway_needs
from gemini_adapter import EXPLAIN_INSTRUCTION, GeminiAdapter
from main import create_app
from pathway_fit import suggest
from riasec import ITEMS, score

# A student who likes research and helping people but not the machine questions.
LEVELS = {"R": 2, "I": 4, "A": 3, "S": 4, "E": 2, "C": 2}
ANSWERS = {i["id"]: LEVELS[i["type"]] for i in ITEMS}


def test_facts_match_the_result_page_order_and_percentages():
    facts = build_facts(ANSWERS)
    page = sorted(suggest(score(ANSWERS)["ranking"])["scores"].items(), key=lambda kv: -kv[1])
    assert [(p["name_ar"], p["percent"]) for p in facts["pathways"]] == [
        (name.replace("مسار ", ""), math.floor(v * 100 + 0.5)) for name, v in page]


def test_percent_rounds_half_up_like_the_page():
    # These answers give Engineering 22.5%: the page (JavaScript Math.round) shows 23%.
    picks = [1, 2, 1, 3, 4, 4, 4, 3, 4, 1, 2, 2, 2, 1, 1, 3, 2, 1]
    answers = {item["id"]: picks[k] + 1 for k, item in enumerate(ITEMS)}
    eng = next(p for p in build_facts(answers)["pathways"] if "الهندسة" in p["name_ar"])
    assert eng["percent"] == 23
    assert page_percent(0.225) == 23 and page_percent(0.224) == 22


def test_engineering_ranks_low_because_hands_on_answers_were_low():
    assert pathway_needs()["مسار الهندسة وعلوم الحاسب"] == ["R", "I"]
    eng = next(p for p in build_facts(ANSWERS)["pathways"] if "الهندسة" in p["name_ar"])
    assert eng["missing_interests"] == ["الشغل العملي والتقني"]
    text = fallback_text(build_facts(ANSWERS))
    assert "الشغل العملي والتقني" in text and "القرار ليك" in text
    assert "Holland" not in text and "RIASEC" not in text


def test_tentative_and_priority_are_explained():
    skipped = [i["id"] for i in ITEMS[:9]]
    partial = {k: v for k, v in ANSWERS.items() if k not in skipped}
    facts = build_facts(partial, skipped)
    assert facts["tentative"] and facts["answered"] == 9
    assert fallback_text(facts).startswith("دي نتيجة مبدئية من 9")
    flipped = build_facts(ANSWERS, priority="R")
    assert flipped["priority"]["changed_first"] is True
    assert "اتغيّر من «الآداب والفنون» لـ«الطب وعلوم الحياة»" in fallback_text(flipped)


def test_explain_mode_without_model_uses_the_plain_facts():
    body = TestClient(create_app()).post("/chat", json={
        "message": "ليه طلعلي المسارات دي؟", "mode": "explain_result",
        "result": {"answers": ANSWERS}}).json()
    assert body["sources"] == [] and "الهندسة وعلوم الحاسب" in body["reply"]
    assert TestClient(create_app()).post("/chat", json={
        "message": "x", "mode": "explain_result"}).status_code == 422


def test_explain_mode_sends_only_the_facts_to_the_model():
    calls = []

    class Interactions:
        def create(self, **kwargs):
            calls.append(kwargs)
            return SimpleNamespace(status="completed", output_text="الآداب طلع الأول عشان بتحب القراية.")

    adapter = GeminiAdapter(api_key="synthetic",
                            client_factory=lambda _: SimpleNamespace(interactions=Interactions()))
    facts = build_facts(ANSWERS)
    reply = asyncio.run(adapter.generate("ليه؟", explain=facts))
    assert reply == "الآداب طلع الأول عشان بتحب القراية."
    payload = json.loads(calls[0]["input"])
    assert payload["result_facts"] == json.loads(json.dumps(facts, ensure_ascii=False))
    assert "evidence" not in payload and calls[0]["system_instruction"] == EXPLAIN_INSTRUCTION


def test_score_reports_the_first_pathway_without_priority():
    client = TestClient(create_app())
    body = client.post("/riasec/score", json={"answers": ANSWERS, "priority": "R"}).json()
    assert body["first_without_priority"] == "مسار الآداب والفنون"
    assert body["holland_suggestion"]["nearest"][0] != body["first_without_priority"]
    assert "first_without_priority" not in client.post("/riasec/score", json={"answers": ANSWERS}).json()


def test_fixed_notes_come_before_the_model_text():
    class Gen:
        async def generate(self, *args, **kwargs):
            return "الطب طلع الأول."
    body = TestClient(create_app(generator=Gen())).post("/chat", json={
        "message": "ليه؟", "mode": "explain_result",
        "result": {"answers": ANSWERS, "priority": "R"}}).json()
    first, rest = body["reply"].split("\n\n", 1)
    assert "اتغيّر من" in first and "مش بسبب إجاباتك" in first
    assert rest == "الطب طلع الأول."
