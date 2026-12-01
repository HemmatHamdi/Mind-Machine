# Masari backend — Gemini API

FastAPI `POST /chat` keeps HTTP Basic authentication and a per-user, in-process
rate limit. Its opt-in model adapter can call Google's **Gemini 3.5 Flash-Lite**
(`gemini-3.5-flash-lite`) once for an answer, plus an optional history rewrite.

The app combines seven reviewed FAQ summaries, an expanded Baccalaureate corpus
(33 reviewed passages across 10 sources), and a separately attributed school
pathway subject table. The assessment and local responses need no API key.
Maspero is the National Media Authority website; its 12 November 2026 article
attributes these FAQs to the Ministry of Education. This is a Ministry-attributed
government-media report, **not a reviewed original decree**. The expanded corpus
includes the full Gazette scan of Decree 150/2026 (articles 1–11 and both tables),
plus secondary reporting where the original is unavailable; every secondary
passage carries a visible notice. This is still a guidance aid, not a legally
authoritative document. Do not use real student data.

## Grounding and source status

After authentication and rate limiting, `/chat` first handles local introductions,
subject tables, university/school clarification and out-of-scope shopping clauses.
For other questions it retrieves reviewed Arabic passages (BM25) and relevant subject
rows for named school pathways → Gemini → citation-ID check → links/review dates.
No vector database, embeddings, new account, network scraper or paid fallback is
needed in default BM25 mode. Requests accept `message` and optional `history`;
responses contain `reply`. History has at most three user/assistant items, each
with at most 600 characters. The frontend retains them only in page memory.

`data/knowledge.json` contains one reviewed report and two pending source records:

- [Maspero FAQ report](https://www.maspero.eg/egypt/2026/11/12/1005044/التعليم-تستعرض-الأسئلة-الشائعة-وإجاباتها-حول-نظام-شهادة-البكالوريا-المصرية):
  full text reviewed on 22 November 2026. The publisher's
  [about page](https://www.maspero.eg/page/1) identifies `maspero.eg` as its unified
  website. Seven team-written summaries preserve the report's conditions and
  exceptions: financial culture assessment, second-language restrictions,
  guidance meetings, exam Arabization, attendance, projects and transfer after
  failing second-year General Secondary. No images or full article text are copied.

- Decree 213/2025: the Gazette catalogue identifies the decree, but the PDF link
  requests a copy. The legal text has not been reviewed.
- Ministry statement of 17 August 2026: direct fetch and browser returned 403.

The full Gazette scan of Decree 150/2026 is not a pending record: its verified
passages live in `baccalaureate.json` under `decree_150_2026_lawhub`.

The report has `status: reviewed_report`, not `verified`. A passage's `verified:
true` means its summary was checked against its named source, not against an
unavailable decree. Every answer citing the report gets a backend-added notice
identifying the publisher, publication date and original-decree limitation.
This notice is also sent with the evidence to the model. The pending decrees
remain excluded. The separate pathway table in `guide.py` uses source `[S1]`,
the full Gazette scan of articles 2 and 3. It is `verified`; every table or
generated comparison citing it includes the link and the provenance note.
Register entries S2–S5 point to the other reviewed sources; they are not model
evidence by themselves.

At startup the backend also loads `data/baccalaureate.json` if present. It uses
the same `sources` map and `passages` list as `knowledge.json`. Source IDs and
passage IDs must each be unique across both files, including pending records;
the pathway register's citation IDs are reserved. `/sources` lists the eligible
passages from both files, with their own publisher, URL, review date and status.
Use `reviewed_report` and a source-specific `notice` for secondary reporting.

### Data files

| File | Role |
| --- | --- |
| `data/knowledge.json` | Original seven Maspero FAQ summaries plus pending source records |
| `data/baccalaureate.json` | 33-passage expanded corpus described below |
| `data/pathway_rules.json` | RIASEC-to-pathway suggestion rules |
| `data/riasec_source.json` | RIASEC item provenance note |
| `data/research_notes/دليل البكالوريا المصرية/*.md` | Human-readable verification notes with URLs |

### Expanded corpus (`data/baccalaureate.json`)

All 33 passages were checked on 30 November 2026. They cover:

- system overview, optional/free status, three years, equivalence and the four pathways;
- grade 1 subjects and its separate result, including subjects outside the total,
  physical education and the single optional activity;
- grade 2 and grade 3 core/pathway subjects for all four pathways;
- the grade-2 and grade-3 tables: weekly lesson counts and marks (27/23 hours;
  400/200 added marks; financial culture and PE outside the total; religion 70%
  outside the 600);
- the 600-point total, highest-attempt rule and transmission of attempts to coordination;
- exam windows (grade 2: May/July; grade 3: June/August) and the four-year rule;
- fees: free first chance; 200 EGP per subject for the second chance, and 200 EGP
  per subject for grade-3 students taking grade-2 subjects, per Decree 150/2026
  articles 4–5; Law 169/2025 caps the total at 400 EGP per subject, and a November
  2026 report says the same 200 EGP applies to third and fourth chances — that
  report is kept separate and the cap question remains open;
- the reported 50% pass mark (with an explicit caveat), religion at 70%, and the
  60% assessment condition plus 85% attendance as separate requirements;
- the 50% MCQ / 50% essay format from 2026/2027;
- track change in grade 3, the ban on transfers between secondary systems,
  grade-9 international admission, inclusion, medical excuses, home students
  and licensed private schools;
- university coordination and the published college lists for each pathway.

Source statuses are deliberately mixed:

- `decree_150_2026_lawhub`, `ministry_2026_08_27` and `ministry_2025_09_17`
  are `verified`. The first is the full eight-page Gazette scan, including
  articles 4–5 and both tables, with a signed page 5. The two Ministry pages
  were read on the official site. The 27 August page's college lists are
  republished from a joint July 2025 statement, so the four `BAC_COLLEGES_*`
  passages cite the Ahram reproduction instead and carry a secondary-source
  notice.
- The remaining seven sources are `reviewed_report`: full law text or
  Ministry-attributed reporting republished by Youm7, LawHub, El-Aosboa,
  Al-Masry Al-Youm, El-Watan and Ahram. Each has a visible notice and is never
  presented as the Gazette original.

**Verification gaps.** The Gazette scan closes Decree 150/2026 articles 4–5 and
the two tables. Still open: the exact legal text setting the 50% pass mark for
the six certificate subjects; the original fee decision needed to reconcile the
200 EGP paid-chance fee with the 400 EGP per-subject cap across four academic
years; a Ministry circular listing licensed Baccalaureate private schools; the
daily exam timetable and per-paper specifications; and admission cutoffs for the
graduating cohort. The corpus reports the 50% figure with a caveat and directs
the student to the school.

To add original-document evidence, first obtain a public Ministry/Gazette document and review its
relevant text and date. Set its source `status` to `verified` only after this
review. Add short, accurate passages (preferably under 600 characters each):

```json
{
  "id": "DOC213_A1",
  "source_id": "decree_213_2025",
  "title": "Reviewed topic and article number",
  "text": "Replace with the reviewed passage, not an AI guess.",
  "checked_on": "YYYY-MM-DD",
  "verified": false,
  "questions": ["سؤال مصري قصير", "صيغة ثانية للسؤال"]
}
```

This is a schema example, not education content. Use unique passage IDs consisting
of uppercase letters, digits or underscores. Set `verified` to `true` only after
checking the text against the actual official source. Record the article/page in
the title, preserve conditions/exceptions, and restart the backend after changes.
No unreviewed passage should be enabled just to make a demo return a model answer.

BM25 indexes title, text and sample questions with consistent document-length
statistics (k1=1.5, b=0.75). It returns at most three eligible passages, in score
order. The provisional guard accepts a normalized exact written sample question,
one coherent sample with at least two shared tokens and Jaccard >=0.6, full
content-token coverage with at least two tokens, or a BM25 score >=3 with at least
two matching content tokens and query coverage >=0.5. It never pools unrelated
aliases to establish support. Aliases remain search hints, not factual evidence.
These thresholds are provisional, not validated safety guarantees:
`BM25_GUARD_MIN=3`, `BM25_GUARD_TOKENS=2`, `BM25_GUARD_COVERAGE=0.5`,
`BM25_ALIAS_COVERAGE=0.6`. The tuning-only sweep chose coverage 0.5 for 13/53
in-scope hit@3 and 1/16 out-of-scope retrieval false positives. Coverage 0.6 gave
10/53 and 0/16; 0.4 gave 17/53 and 2/16. This is a substantial recall limitation.

### Optional hybrid retrieval

`RETRIEVAL_MODE=bm25` is the default and does not import embeddings or ONNX.
Install `requirements-hybrid.txt` and provide the local multilingual-e5-small
ONNX model and tokenizer under `backend/models/e5` (or `E5_MODEL_DIR`).
From the repository root run `python backend/build_embeddings.py`.
The build uses CPU ONNX, masked mean pooling, L2 normalization, 512-token
truncation, `query: ` for queries/sample questions and `passage: title. text`
for passage bodies. Dense scores take the maximum across each passage's units.
`RETRIEVAL_MODE=hybrid` fuses full BM25/dense rankings with RRF k=60.
The model/cache load lazily and are shared in-process; missing resources or a
corpus-hash mismatch log a warning and fall back to guarded BM25.
Async chat moves hybrid retrieval off the event loop; query vectors have a
128-entry LRU. Restart after replacing a cache/model.

`ABSTAIN_ENABLED=false` by default. When enabled, hybrid requires both
`DENSE_MIN=0.88` and `BM25_MIN=3.0`. These are provisional, not validated.
Un-gated hybrid retrieves on all out-of-scope examples in the measured sets.
The reused `testset_holdout.json` is a regression set, not fresh validation.
The canonical evaluator is `eval/eval_retrieval.py`; reported rows call backend
retrieval, with independent BM25/RRF calculations only as cross-checks.

The prompt limits facts to retrieved evidence. An answer must cite retrieved
`[PASSAGE_ID]` values; missing or unknown IDs and model-written URLs cause the
fixed handover instead. The backend appends only reviewed links and review dates.
Citation validation does **not** prove that every claim follows from its cited
passage. Real answer quality, mixed-topic questions, personal-choice refusals and
prompt injection still need evaluation before using this with students.

## Setup

```bash
cd backend
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
[ -f .env ] || cp .env.example .env
python create_chat_user.py --username demo
```

## Configuration

`MASARI_DEMO_NO_LOGIN=true` enables a local educational demo on `127.0.0.1`
only (also accepts a direct `::1` peer). It defaults OFF; only the exact value
`true` enables it. Never enable it on a deployed or shared instance. Loopback
requests share the `demo` rate-limit bucket; non-loopback requests still require
HTTP Basic authentication. Invalid limiter configuration still fails closed.
The user may add this variable to their own local `backend/.env`. Keep the
server bound to `127.0.0.1`. Public `GET /config` exposes only the boolean
`demo_no_login` capability.

Set these in the backend runtime's secrets/configuration; never commit `.env`:

| Name | Required value | Purpose |
| --- | --- | --- |
| `CHAT_AUTH_USERS` | Created by `create_chat_user.py` | HTTP Basic accounts |
| `GEMINI_API_KEY` | Key for a Google AI Studio **Free Tier** project | Authenticates Gemini API requests |
| `GEMINI_EXECUTION_APPROVED` | Keep unset/`false` until a separately approved live test | Explicitly enables model calls |
| `GEMINI_FREE_PLAN_CONFIRMED` | Set `true` after confirming your project tier | `false` blocks live calls; older configs without this setting retain their existing execution opt-in |
| `MASARI_OFFLINE_DEMO` | Optional, default `false` | `true` quotes local passages instead of using Gemini, even if enabled |
| `CHAT_RATE_LIMIT_REQUESTS` | Optional; default `10` | Per-user request limit |
| `CHAT_RATE_LIMIT_WINDOW_SECONDS` | Optional; default `60` | Rate-limit window |

Use a Free Tier project with billing/paid usage disabled. This code does not detect
the Google project tier or prevent paid usage if the key is attached to a billed
project. Google may use Free Tier prompts and responses to improve its products;
`store=False` disables interaction-history storage but does not change that Free
Tier data-use policy. Keep tests fictional and do not send personal information.
The model's availability and quotas depend on Google's current account limits.

Run the same single-process app for local, offline-demo and live chat:

```bash
python -m uvicorn main:app --host 127.0.0.1 --port 8000 --workers 1
```

The adapter makes at most two model requests, without retry or paid fallback:
an optional retrieval-only rewrite when history is supplied, then an answer
using the original question. Rewrite failure, empty output or >300 characters
silently uses the original query. No request is made at startup; without history,
no model request is made when no evidence is found. Unsupported questions
(for example, tuition or admission cutoffs) receive a referral. `GET /` serves
the shared chat/assessment page, `GET /sources` lists provenance, `GET /health`
checks the server only, and `GET /riasec/items` and `POST /riasec/score` provide
the rule-based assessment. Use `/docs` for interactive request schemas.

### Known limits

Citation validation proves only that IDs belong to retrieved evidence, not that
the cited passage supports a claim or answers the whole question. Whole-question
support, concise 3–5-line answers and input-as-data protections are prompt rules,
not semantic validators. Unspecified pass-mark questions ask for grade/material.
History rewrite and answer formatting are unit-tested with a fake client, not
tested against the real model. No live Gemini evaluation was performed.
Three original ranking assertions currently fail (grade-2 subjects, grade-3
subjects, and ambiguous pass mark); their expectations remain unchanged pending
the product decision. The frontend history behavior has not been browser-tested.

## Test the API

```bash
curl -s -u demo \
  -H 'Content-Type: application/json' \
  -d '{"message":"متى لقاءات المرشد التعليمي في أولى ثانوي؟"}' \
  http://localhost:8000/chat
```

Local responses remain available with model execution off. A request requiring
generation returns `503` unless live or offline demo mode is configured.
A successful authenticated request returns `{"reply":"..."}`. A matched FAQ can produce a model
answer with source IDs, the report attribution, its link and review date. An
unsupported question returns the fixed source-unavailable message without a model
request. The curl above is a **live inference** if execution is enabled; do not
run it until separately approved.

One separately approved live request at commit `6afd480` returned HTTP 200 through
the local FastAPI TestClient and from Gemini. The question was
`متى لقاءات المرشد التعليمي في أولى ثانوي؟`. The answer correctly identified the
second term, cited `[FAQ_GUIDANCE]`, included the report notice/link, and did not
invent an administrative deadline. Exactly one outbound request was observed,
with no retry or fallback. This is local integration evidence, not a deployed
backend test or a full answer-quality evaluation. No further inference is approved.

## Offline tests

```bash
pip install -r requirements-dev.txt
python -m pytest tests -q
```

Tests use fake Gemini responses and blocked outbound networking. They verify
request wiring only; they do not prove the real API key, model access, free-tier
status, quota, or a live grounded response. Retrieval tests use the reviewed
report corpus and fictional fixtures under `example.invalid`; fictional fixtures
are not shipped as real data. API wiring tests use fake model output.
`tests/test_baccalaureate.py` additionally checks that the expanded corpus has
no pending or unverified records, that its notices are attached by `/sources`
and by `cited_reply`, that the 33 topics retrieve the intended passage, and that
the new aliases do not displace the seven Maspero FAQ answers. The full offline
suite is 193 passed, 1 skipped (the skip needs Windows symlink privileges).

Official references:
- [Gemini 3.5 Flash-Lite model](https://ai.google.dev/gemini-api/docs/models/gemini-3.5-flash-lite)
- [Gemini API getting started](https://ai.google.dev/gemini-api/docs/quickstart)
- [Gemini API pricing and Free Tier terms](https://ai.google.dev/gemini-api/docs/pricing?model=gemini-3.5-flash-lite)
