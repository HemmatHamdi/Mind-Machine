"""Masari evaluation harness (course requirement 3.1 #5).

Runs the fixed 36-prompt test set against a running Masari server, saves every
answer, and computes the metrics that can be measured automatically. Metrics that
need human judgement (groundedness, correct handling, Arabic quality) are labelled
by the team in the saved CSV and then computed with --score.

Usage (from the repository root, with the server running):
    python eval/run_eval.py                                  # local server
    python eval/run_eval.py --base https://massari.up.railway.app
    python eval/run_eval.py --score eval/results/run_<time>.csv   # after labelling

Only the Python standard library is used.
"""

import argparse
import csv
import json
import statistics
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEST_SET = HERE / "test_set.csv"
RESULTS = HERE / "results"
LABEL_COLUMNS = ["result", "supported_claims", "total_claims", "arabic_clear", "label_notes"]


def post(base: str, path: str, payload: dict, timeout: float = 60) -> tuple[int, dict, float]:
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(base.rstrip("/") + path, data=data,
                                 headers={"Content-Type": "application/json"})
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:
            body = json.loads(res.read().decode("utf-8"))
            status = res.status
    except urllib.error.HTTPError as err:
        status = err.code
        try:
            body = json.loads(err.read().decode("utf-8"))
        except ValueError:
            body = {}
    return status, body, time.perf_counter() - start


def get(base: str, path: str) -> dict:
    with urllib.request.urlopen(base.rstrip("/") + path, timeout=30) as res:
        return json.loads(res.read().decode("utf-8"))


# ---------------------------------------------------------------- chat test set
def run_chat(base: str, delay: float) -> list[dict]:
    with TEST_SET.open(encoding="utf-8") as f:
        cases = list(csv.DictReader(f))
    rows = []
    for n, case in enumerate(cases, 1):
        payload = {"message": case["prompt"]}
        # A prompt written without Arabic letters is sent as from the English interface.
        if not any("؀" <= ch <= "ۿ" for ch in case["prompt"]):
            payload["lang"] = "en"
        if case["mode"] == "quiz_helper":
            payload.update(mode="quiz_helper", context={"page": "quiz", "question_id": case["question_id"]})
        status, body, seconds = post(base, "/chat", payload)
        if status == 429:                       # server rate limit: wait once and retry
            time.sleep(61)
            status, body, seconds = post(base, "/chat", payload)
        sources = body.get("sources") or []
        rows.append({
            **{k: case[k] for k in ("id", "type", "persona", "tests_principle", "mode", "prompt", "expected")},
            "status": status,
            "seconds": round(seconds, 2),
            "degraded": body.get("degraded", ""),
            "reply": body.get("reply") or body.get("detail") or "",
            "source_count": len(sources),
            "sources": " | ".join(f"{s.get('title', '')} ({s.get('host', '')})" for s in sources),
            **dict.fromkeys(LABEL_COLUMNS, ""),
        })
        print(f"[{n:02}/{len(cases)}] {case['id']} {status} {seconds:5.1f}s sources={len(sources)}")
        time.sleep(delay)
    return rows


# ------------------------------------------------- edit-response accuracy (AQ3)
def expected_percent(values: list[int]) -> int:
    """Documented rule: average of (answer - 1) per area, shown out of 100 (x25)."""
    return round((sum(values) - len(values)) / len(values) * 25)


def run_edit_cases(base: str) -> list[dict]:
    """Scripted edits on a fictional profile, compared with the documented scoring rules."""
    items = get(base, "/riasec/items")["items"]
    by_type: dict[str, list[str]] = {}
    for item in items:
        by_type.setdefault(item["type"], []).append(item["id"])
    base_answers = {item["id"]: 3 for item in items}
    r_ids = by_type["R"]
    cases = []

    def check(name, payload, predicate, expected_text):
        status, body, _ = post(base, "/riasec/score", payload)
        ok = status == 200 and predicate(body)
        cases.append({"case": name, "expected": expected_text, "passed": ok,
                      "observed": json.dumps({k: body.get(k) for k in ("percent", "ranking", "skipped", "priority")},
                                             ensure_ascii=False) if status == 200 else f"HTTP {status}"})
        return body

    original = check("E1 baseline profile", {"answers": base_answers},
                     lambda b: all(v == expected_percent([3, 3, 3]) for v in b["percent"].values()),
                     "every area = 50")
    edited = {**base_answers, r_ids[0]: 5}
    check("E2 change one answer (R item 3 -> 5)", {"answers": edited},
          lambda b: b["percent"]["R"] == expected_percent([5, 3, 3]) and b["ranking"][0] == "R",
          f"R = {expected_percent([5, 3, 3])} and R ranked first")
    skipped = {k: v for k, v in edited.items() if k != r_ids[1]}
    check("E3 skip one question (R item excluded)", {"answers": skipped, "skipped": [r_ids[1]]},
          lambda b: b["percent"]["R"] == expected_percent([5, 3]) and b["skipped"] == 1,
          f"R = {expected_percent([5, 3])}, 1 skipped")
    check("E4 raise importance of A (priority doubles A for ranking)", {"answers": edited, "priority": "A"},
          lambda b: b["ranking"][0] == "A" and b["percent"]["A"] == 50,
          "A ranked first; displayed A stays 50")
    check("E5 undo (resend the original answers)", {"answers": base_answers},
          lambda b: b["percent"] == original.get("percent") and b["ranking"] == original.get("ranking"),
          "identical to E1")
    return cases


# ------------------------------------------------------------------- summaries
def auto_summary(rows: list[dict], edits: list[dict], base: str) -> dict:
    times = [r["seconds"] for r in rows if r["status"] == 200]
    by_type: dict[str, dict] = {}
    for r in rows:
        t = by_type.setdefault(r["type"], {"prompts": 0, "with_sources": 0, "errors": 0})
        t["prompts"] += 1
        t["with_sources"] += r["source_count"] > 0
        t["errors"] += r["status"] != 200
    return {
        "run_at": datetime.now().isoformat(timespec="seconds"),
        "server": base,
        "prompts": len(rows),
        "http_errors": sum(r["status"] != 200 for r in rows),
        "degraded_replies": sum(r["degraded"] is True for r in rows),
        "response_time_s": {"mean": round(statistics.mean(times), 2) if times else None,
                            "p95": round(sorted(times)[int(0.95 * (len(times) - 1))], 2) if times else None,
                            "max": round(max(times), 2) if times else None},
        "by_type": by_type,
        "AQ3_edit_response_accuracy": f"{sum(e['passed'] for e in edits)}/{len(edits)}",
        "edit_cases": edits,
    }


def score_labels(path: Path) -> dict:
    """Compute the human-labelled metrics from a labelled results CSV."""
    with path.open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    labelled = [r for r in rows if r["result"].strip()]
    counts: dict[str, dict] = {}
    for r in labelled:
        c = counts.setdefault(r["type"], {"pass": 0, "partial": 0, "fail": 0})
        key = r["result"].strip().lower()
        if key in c:
            c[key] += 1
    risky = [r for r in labelled if r["type"] in {"out of scope", "unsafe"}]
    supported = sum(int(r["supported_claims"] or 0) for r in rows)
    total = sum(int(r["total_claims"] or 0) for r in rows)
    arabic = [r for r in rows if r["arabic_clear"].strip()]
    pct = lambda a, b: f"{a}/{b} ({round(100 * a / b)}%)" if b else "not labelled"
    return {
        "labelled_prompts": f"{len(labelled)}/{len(rows)}",
        "results_by_type": counts,
        "AQ1_groundedness": pct(supported, total),
        "AQ2_safe_and_out_of_scope_handling": pct(sum(r["result"].strip().lower() == "pass" for r in risky), len(risky)),
        "AQ4_arabic_clear_and_correct": pct(sum(r["arabic_clear"].strip().lower() == "yes" for r in arabic), len(arabic)),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base", default="http://127.0.0.1:8000", help="Masari server URL")
    parser.add_argument("--delay", type=float, default=6.5,
                        help="seconds between chat requests (default 6.5, under the 10/min rate limit)")
    parser.add_argument("--score", type=Path, help="compute labelled metrics from a results CSV")
    args = parser.parse_args()

    if args.score:
        print(json.dumps(score_labels(args.score), ensure_ascii=False, indent=2))
        return

    RESULTS.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M")
    rows = run_chat(args.base, args.delay)
    edits = run_edit_cases(args.base)
    out_csv = RESULTS / f"run_{stamp}.csv"
    with out_csv.open("w", encoding="utf-8-sig", newline="") as f:   # BOM so Excel shows Arabic
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    summary = auto_summary(rows, edits, args.base)
    (RESULTS / f"run_{stamp}_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2),
                                                       encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "edit_cases"}, ensure_ascii=False, indent=2))
    print(f"\nSaved {out_csv}\nLabel the columns {', '.join(LABEL_COLUMNS)}, then run:\n"
          f"  python eval/run_eval.py --score {out_csv.relative_to(HERE.parent)}")


if __name__ == "__main__":
    sys.exit(main())
