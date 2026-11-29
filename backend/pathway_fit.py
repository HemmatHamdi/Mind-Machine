"""Pathway suggestion from Holland's theory. Documented rule table, no model.

Rules and their source live in data/pathway_rules.json. Same answers, same output.
"""
import json
from pathlib import Path

RULES = json.loads(
    (Path(__file__).parent / "data" / "pathway_rules.json").read_text(encoding="utf-8"))


def suggest(ranking: list[str]) -> dict:
    """ranking: the six interest letters, highest first (from riasec.score)."""
    top3 = set(ranking[:3])
    avg = {}
    for name, majors in RULES["pathways"].items():
        overlaps = [len(top3 & set(m["code"])) / len(top3 | set(m["code"]))
                    for m in majors]
        avg[name] = round(sum(overlaps) / len(overlaps), 3)
    best = max(avg.values())
    nearest = [n for n, v in avg.items() if best - v <= RULES["close_margin"]]
    nearest.sort(key=lambda n: -avg[n])
    return {"nearest": nearest, "scores": avg, "close": len(nearest) > 1}
