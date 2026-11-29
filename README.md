# Masari — Egyptian Baccalaureate chatbot demo

Masari is a student project for helping students and families understand the
Egyptian Baccalaureate. The current implementation is a **local, API-first
prototype**, not a complete educational adviser or a deployed production service.

## What works now

- FastAPI `POST /chat`: `message` plus optional recent-message context → `reply`
  and, for pathway-choice requests, optional guidance `actions`; HTTP Basic
  authentication and single-process per-user rate limiting remain enabled.
- The chat sends at most the 10 most recent messages as temporary context. It is
  held in the open page only; refresh clears the conversation and the server
  does not store it.
- Local Arabic keyword/BM25 retrieval over 24 reviewed evidence summaries. The
  corpus covers Maspero FAQs, a reviewed scan of decree 150/2026, a report of
  decree 213/2025, and a Cairo Governorate admissions explainer. Each source's
  limitations and attribution are documented in `backend/data/SOURCE_REVIEW.md`.
- Optional Gemini 3.5 Flash-Lite generation. It is disabled by default, uses
  retrieved evidence only, checks citation IDs, and has no automatic retry or
  paid fallback.
- Deterministic RIASEC questionnaire/scoring endpoints. Introductions, ambiguous
  computer-science questions, counselor prompts, and pathway-choice handovers can
  be answered without a model request.
- The chat offers either a school-counselor handover or a separate 18-question
  interest exercise when a student asks the bot to choose a pathway. The exercise
  shows an interest profile, not a pathway recommendation.
- Chat and interest exploration are separate in-page views at `/`. Switching
  views keeps the same address and browser tab. The current interface is served
  from `frontend/current/`; older interfaces are preserved under `frontend/legacy_*`.

This is a local demo, not a complete or legally authoritative education guide.
The corpus includes reviewed media reports and a team-reviewed scan; it is not
equivalent to direct verification of every rule against an original government
publication. Unsupported questions receive a referral instead of a model-memory
answer. The 18REST survey's Arabic wording has not been reviewed by a specialist;
its result is not evidence that a Baccalaureate pathway is suitable for a student.

## Quick start

```bash
cd backend
python -m venv .venv
```

Activate the environment and install dependencies:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

On macOS/Linux, use:

```bash
source .venv/bin/activate
python -m pip install -r requirements.txt
test -f .env || cp .env.example .env
```

Then create a demo account and start the one-process server:

```bash
python create_chat_user.py --username demo
uvicorn approved_main:app --host 127.0.0.1 --port 8000 --workers 1
```

The setup steps leave any existing `.env` intact. Open `http://127.0.0.1:8000/`
for chat and use the **أسئلة الاستكشاف** tab at the top for the question cards,
or open `/docs` for API documentation. The interface and RIASEC endpoints work
without a model key; model-backed factual replies stay disabled until the
approval flag is explicitly enabled.

## Setup and API testing

The only backend is [`backend/`](backend/README.md). If you do not already have a
private `.env`, create it from the example:

Configure `CHAT_AUTH_USERS` using the account-creation script. Keep `GEMINI_API_KEY`
in the private `.env` or a secrets manager, never in source code or browser code.
Use a Google AI Studio Free Tier project with billing disabled; the application
cannot verify the project's billing tier. Keep `GEMINI_EXECUTION_APPROVED=false`
until a live model request is separately approved.

By default, model execution is disabled. Only after explicitly approving live
usage, set `GEMINI_EXECUTION_APPROVED=true` and start:

```bash
uvicorn approved_main:app --host 127.0.0.1 --port 8000 --workers 1
```

Do not start multiple workers: limits are held in process memory. Starting the
server does not itself send a model request. `uvicorn main:app` always leaves
generation disabled; `approved_main:app` enables it only when the approval flag
is true. The active browser interface and interactive API documentation are at
`/` and `/docs`.

This example prompts for the demo account password. It sends a live model request
only if model execution has been enabled:

```powershell
curl.exe -sS -u demo `
  -H "Content-Type: application/json" `
  -d '{"message":"متى لقاءات المرشد التعليمي في أولى ثانوي؟"}' `
  http://127.0.0.1:8000/chat
```

In macOS/Linux, use `curl` and replace PowerShell backticks with `\` line
continuations. This sends a live model request only if model execution is enabled.

See [backend configuration, source review and error behavior](backend/README.md).
Use fictional questions, not student personal information.

## Verification and limits

Offline tests use fake model responses and block outbound networking. They do not
call Gemini or consume inference quota:

```bash
cd backend
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

macOS/Linux:

```bash
source .venv/bin/activate
```

Then run:

```bash
pip install -r requirements-dev.txt
python -m pytest tests -q
```

The prototype does not cover every pathway, subject, fee or admission rule.
Lexical retrieval and valid citation IDs do not guarantee factual correctness.
There is no conversation memory, personalized assessment, or automated human
handover. The present handover is a text referral.

## Submission files and historical work

Week 2–4 documents, the Week 5 prompt log, Mermaid flow/architecture diagrams,
Golden Rules checklist and earlier demo recording are preserved. These capture
the team's design and earlier milestones; planned features and the older demo
do not prove the current Gemini integration.

The older duplicate `Backend_masari/` implementation was consolidated into
`backend/`. Its useful counselor/clarification behavior is retained as
deterministic backend logic; its stale direct-provider implementation and
hard-coded subject answers were not carried forward because the current Gemini
adapter uses the reviewed evidence corpus. The former UI files are preserved
unchanged under `frontend/legacy_*`.
