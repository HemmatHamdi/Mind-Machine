import pytest
from fastapi.testclient import TestClient

from main import create_app
from riasec import ITEMS, score


def answers(value=3, **overrides):
    result = {item["id"]: value for item in ITEMS}
    result.update(overrides)
    return result


def test_items_match_paper_three_per_type():
    assert len(ITEMS) == 18
    for t in "RIASEC":
        assert sum(i["type"] == t for i in ITEMS) == 3


def test_percentages_from_documented_rule():
    low = score(answers(1))
    high = score(answers(5))
    mid = score(answers(3))
    assert set(low["percent"].values()) == {0}
    assert set(high["percent"].values()) == {100}
    assert set(mid["percent"].values()) == {50}


def test_ranking_and_code():
    a = answers(1)
    for item in ITEMS:
        if item["type"] == "I":
            a[item["id"]] = 5
        if item["type"] == "S":
            a[item["id"]] = 4
        if item["type"] == "A":
            a[item["id"]] = 2
    r = score(a)
    assert r["code"] == "ISA"
    assert r["percent"]["I"] == 100


def test_ties_use_fixed_order_and_say_so():
    r = score(answers(3))
    assert r["code"] == "RIA"
    assert r["tie_broken_by_fixed_order"] is True


@pytest.mark.parametrize("bad", [0, 6, 2.5, True, "4"])
def test_invalid_answer_rejected(bad):
    with pytest.raises(ValueError):
        score(answers(INT1=bad))


def test_missing_and_unknown_rejected():
    partial = answers()
    del partial["INT1"]
    with pytest.raises(ValueError):
        score(partial)
    with pytest.raises(ValueError):
        score(answers(X=3))


def test_endpoints_deterministic_and_edit_then_undo():
    client = TestClient(create_app())
    first = client.post("/riasec/score", json={"answers": answers(2)}).json()
    edited = client.post("/riasec/score", json={"answers": answers(2, INT1=5)}).json()
    assert edited["percent"]["R"] > first["percent"]["R"]
    undone = client.post("/riasec/score", json={"answers": answers(2)}).json()
    assert undone == first


def test_endpoint_rejects_incomplete():
    client = TestClient(create_app())
    assert client.post("/riasec/score", json={"answers": {"INT1": 3}}).status_code == 422


def test_items_and_sources_and_page():
    client = TestClient(create_app())
    data = client.get("/riasec/items").json()
    assert len(data["items"]) == 18 and "translation_note" in data["source"]
    sources = client.get("/sources").json()["passages"]
    assert "FAQ_GUIDANCE" in {p["id"] for p in sources}
    assert all(p["status"] in {"verified", "reviewed_report"} for p in sources)
    page = client.get("/")
    assert page.status_code == 200 and 'dir="rtl"' in page.text


def test_pathway_names_and_no_mapping_note():
    client = TestClient(create_app())
    pathways = client.get("/riasec/items").json()["source"]["pathways"]
    assert len(pathways["names"]) == 5
    assert pathways["names"][-1] == "لسه مش عارف"
    assert "مفيش ربط رسمي" in pathways["no_mapping_note"]
    assert "pathway" not in client.post("/riasec/score", json={"answers": answers(3)}).json()


def test_holland_suggestion_is_rule_based_and_documented():
    from pathway_fit import RULES, suggest
    assert RULES["source_url"].startswith("https://")
    assert all(m["code"].isalpha() for ms in RULES["pathways"].values() for m in ms)
    assert suggest(list("RICASE"))["nearest"] == ["مسار الهندسة وعلوم الحاسب"]
    assert suggest(list("ECSRIA"))["nearest"][0] == "مسار الأعمال"
    assert suggest(list("AISREC"))["nearest"][0] == "مسار الآداب والفنون"
    assert suggest(list("ISRCEA"))["nearest"][0] == "مسار الطب وعلوم الحياة"
    assert suggest(list("RICASE")) == suggest(list("RICASE"))


def test_score_endpoint_returns_suggestion_with_scores():
    client = TestClient(create_app())
    body = client.post("/riasec/score", json={"answers": answers(3)}).json()
    assert body["holland_suggestion"]["nearest"]
    assert set(body["holland_suggestion"]["scores"]) == set(
        client.get("/riasec/items").json()["pathway_rules"]["pathways"])


def test_explicit_skips_are_excluded_and_priority_changes_ranking():
    a = answers(3)
    del a["INT1"]
    base = score(a, skipped=["INT1"])
    weighted = score(a, skipped=["INT1"], priority="C")
    assert base["percent"]["R"] == 50
    assert weighted["percent"] == base["percent"]
    assert weighted["ranking"][0] == "C"
    assert score(a, skipped=["INT1"]) == base
    with pytest.raises(ValueError):
        score(a, skipped=["INT1", "INT4"])


def test_explicit_skips_without_enough_categories_do_not_rank():
    with pytest.raises(ValueError, match="three interest areas"):
        score({"INT1": 3}, skipped=[i["id"] for i in ITEMS if i["id"] != "INT1"])


def test_pathway_comparison_returns_equal_fields_and_provenance():
    client = TestClient(create_app())
    body = client.get("/pathways/compare").json()
    assert len(body["pathways"]) == 4
    assert all(x["year_two"] and x["year_three"] for x in body["pathways"])
    assert body["source"]["articles"] == "2–3"
