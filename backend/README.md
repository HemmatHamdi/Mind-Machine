# Masari backend — Gemini API

FastAPI `POST /chat` keeps HTTP Basic authentication and a per-user, in-process
rate limit. Its opt-in model adapter can call Google's **Gemini 3.5 Flash-Lite**
(`gemini-3.5-flash-lite`) at most once per request, after local evidence retrieval.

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
needed. The public request/response shape remains `message` → `reply`.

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

Retrieval needs at least two meaningful matching words and at least half the
question's meaningful words in a passage; it returns at most three passages.
A passage may also have a `questions` list of Egyptian Arabic question aliases.
Aliases are search hints, not evidence. An exact normalized token-set match takes
priority; a near match needs at least two shared terms and 75% overlap across
the combined distinct terms of the query and one alias. Near matches otherwise
fall behind eligible passage-text matches. A question that reduces to one
meaningful token (for example `هل البكالوريا مجانية` → `مجانية`) may match a
curated alias only when the written question has at least two words and the
token set matches exactly; a bare `مجانية` still returns no evidence.
Weak/no matches return a fixed Arabic referral to the Ministry or school counselor
before creating a model client. This conservative lexical heuristic is not a
semantic relevance or completeness guarantee.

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

The adapter makes at most one model request, without retry or paid fallback.
No request is made at startup or when no evidence is found. Unsupported questions
(for example, tuition or admission cutoffs) receive a referral. `GET /` serves
the shared chat/assessment page, `GET /sources` lists provenance, `GET /health`
checks the server only, and `GET /riasec/items` and `POST /riasec/score` provide
the rule-based assessment. Use `/docs` for interactive request schemas.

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
