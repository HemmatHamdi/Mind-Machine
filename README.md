<div align="center">

<img src="docs/assets/logo.png" alt="Masari logo" width="150">

# مساري · Masari

**Your friendly guide to the new Egyptian Baccalaureate (البكالوريا المصرية).**<br>
Discover your interests, compare the four pathways, and get answers you can trust, with every fact linked to a reviewed source.

### [جرّب مساري الآن · Try Masari live](https://massari.up.railway.app/)

Open the app in your browser and start with the interests quiz. No installation required.

![Python](https://img.shields.io/badge/Python-3.12-3a5bd9?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-14213d?logo=fastapi&logoColor=white)
![Gemini](https://img.shields.io/badge/Gemini-3.5%20Flash--Lite-6fa8ff?logo=googlegemini&logoColor=white)
![Tests](https://img.shields.io/badge/tests-298%20passing-1f7a4d)
![Language](https://img.shields.io/badge/UI-Arabic%20(RTL)-3a5bd9)

*Human-Centred AI project · **Mind & Machine** · Final Year, 2026*

</div>

---

## Table of contents

- [Why Masari?](#why-masari)
- [Screenshots](#screenshots)
- [Features](#features)
- [How it works](#how-it-works)
- [Responsible AI by design](#responsible-ai-by-design)
- [What Masari does not do](#what-masari-does-not-do)
- [Quick start](#quick-start)
- [Configuration](#configuration)
- [Milestone 4 walkthrough](#milestone-4-walkthrough)
- [Testing](#testing)
- [API](#api)
- [Project structure](#project-structure)
- [Course deliverables (docs)](#course-deliverables-docs)
- [Sources and disclaimer](#sources-and-disclaimer)
- [Deploy on Railway](#deploy-on-railway)

---

## Why Masari?

In 2025 Egypt introduced the **Egyptian Baccalaureate**, a new, optional secondary-school system in which
students around 15 years old choose one of four pathways:

| | Pathway |
|---|---|
| 🩺 | **الطب وعلوم الحياة** (Medicine & Life Sciences) |
| 💻 | **الهندسة وعلوم الحاسب** (Engineering & Computer Science) |
| 📊 | **الأعمال** (Business) |
| 🎨 | **الآداب والفنون** (Arts & Humanities) |

Rules are new, scattered across decrees and news reports, and often misunderstood. Students and parents need
**reliable answers in plain Egyptian Arabic**, plus a way to **reflect on their own interests**,
without an AI that makes the decision for them or invents rules.

Masari is that companion: warm and conversational like ChatGPT, but **grounded only in reviewed sources** and
designed so the **final choice always stays with the student and their family**.

---

## Screenshots

| Start | One question at a time | Quiz helper (draggable robot) |
|:---:|:---:|:---:|
| <img src="docs/screenshots/01-start.jpg" width="300"> | <img src="docs/screenshots/02-question.jpg" width="300"> | <img src="docs/screenshots/03-quiz-helper.jpg" width="300"> |

| Grounded answer + sources | "Thinking" while it works | Friendly, remembers the student |
|:---:|:---:|:---:|
| <img src="docs/screenshots/06-chat-answer.jpg" width="300"> | <img src="docs/screenshots/05-chat-thinking.jpg" width="300"> | <img src="docs/screenshots/07-chat-friendly.jpg" width="300"> |

| Result + feedback | Sources and verification status | Phone: chat and menu |
|:---:|:---:|:---:|
| <img src="docs/screenshots/04-result.jpg" width="300"> | <img src="docs/screenshots/08-sources.jpg" width="300"> | <img src="docs/screenshots/09-mobile-chat.jpg" width="140" alt="Chat on a phone"> <img src="docs/screenshots/10-mobile-menu.jpg" width="140" alt="Phone sidebar menu"> |

---

## Features

### 🧭 Interests (اهتماماتك)
- **18 RIASEC questions** (18REST), shown **one at a time** with a progress bar; the next question opens
  automatically after an answer.
- **Rule-based scoring, no AI:** the same answers always give the same result. The result ranks the four
  pathways using Holland's theory and clearly says it is a starting point for reflection, not a decision.
- **Clear AI disclosure on the start screen:** the interest results use written rules; the chat and the quiz
  helper use AI (Gemini) and answer from reviewed official sources; the final decision belongs to the student
  and their family. The note under the chat box repeats that Masari uses AI and can make mistakes.
- **Edit / undo** answers, **skip**, **pause**, and a **tentative result** after a few answers, clearly marked as
  tentative until all questions are answered.
- The result shows a **percentage next to each pathway** so the student can see how close they are.
- **«ليه طلعلي المسارات دي؟»** opens the chat and explains, in plain words, why each pathway came where it did:
  the server re-scores the answers and gives the model only these facts, so the explanation matches the page.
- **Interest importance (principle feature):** choose «أهم اهتمام بالنسبة لك؟» on the result page; that interest
  counts double in the ranking, the pathways update, and Undo restores the previous result. If this changes the
  first pathway, the page says so.
- Optional **"رأيك يهمنا"** feedback form with an optional reason (anonymous; can also go to a Google Sheet).

### 💬 Ask Masari (اسأل مساري)
- A **ChatGPT-style chat** in Egyptian Arabic: greetings, stress, and small talk are welcome. Replies are kept
  short, and casual or off-topic replies carry no sources.
- **Every fact is grounded** in reviewed passages. The answer text stays clean, and the **sources appear as a
  numbered, clickable list under the reply**, each with a short provenance note.
- Shows **"thinking" steps** while it works, then **types the reply live**, with "فكّر لمدة X ثواني" above it.
- **Remembers the student on this device:** chats are saved in the browser (`localStorage`), never on the server.
  "＋ محادثة جديدة" starts a fresh chat **without deleting anything**, and older chats remain the bot's
  long-term memory.
- **Personalised:** uses the latest quiz result and adapts its tone to students or parents.
- Understands **colloquial spelling** (e.g. *"ايه الفرق بين مسار هندسه ومسار اعمال"*).
- Under every reply: **«قولها أبسط»** rewrites it in simpler words (no new facts), **«📌 احفظ في ملاحظاتي»**
  saves it, and **👍 / 👎** rate it; 👎 asks for an optional reason. Ratings are stored anonymously by the
  server (`POST /feedback`, no question text) and, when `RATINGS_URL` is set, in the Google Sheet's "Ratings" tab.
- **Never goes dark:** if Gemini is unavailable (free quota used up, timeout, outage), the chat and the helper
  automatically answer from the reviewed passages, small-talk replies, and built-in question explanations,
  with a short note that the AI is temporarily unavailable.

### 🤖 Quiz helper (the floating robot)
- A **draggable ball** on the Interests and Sources pages (hidden on the main chat).
- Tap it to open a mini chat that **explains the current question**, gives an **everyday example** (and a
  *different* one if asked again), explains why the question matters, and encourages **honest answers**.
  It **never suggests which option to pick**.
- On the Sources page it explains **how reliable each source is**.
- Its conversation is saved with the main chat, so nothing is lost.

### 📝 My notes and 🌐 English
- **«📝 ملاحظاتي»** at the top: personal notes to discuss with family or the counsellor, saved only on the device.
- **English / العربية** switch: the whole interface, the quiz questions and the chat replies switch to English
  (left-to-right). English questions still reach the Arabic reviewed sources.

### 📱 On a phone
- **Interests and Sources** keep the normal header: the Masari logo, notes and language, with the tabs below.
- **In the chat**, one slim row holds a menu button and the three tabs. The menu opens a **sidebar** (the chat
  behind is blurred) with the logo, notes, language and the chat options; Tab and Shift+Tab stay inside it until
  it is closed.
- The chat fits the part of the screen that is really visible, so the message box stays above the keyboard and
  above a browser's own bottom bar. On a touch phone the keyboard closes after sending, so the reply has the screen.
- The chat options button is labelled **«خيارات»** (Options) and turns into a red ✕ while open.

### 📚 Sources (المصادر)
- Every passage with its publisher, review date, and status: **verified** (official Gazette text) or
  **reviewed report** (media copy, not the original decree).

---

## How it works

```mermaid
flowchart LR
    U([Student / parent]) -->|question| FE[Frontend<br/>HTML · CSS · JS]
    FE -->|POST /chat<br/>message + history + memory + profile| API[FastAPI]
    API --> L{Local answer?<br/>greeting · subject table · overview}
    L -- yes --> R
    L -- no --> RET[Retrieval<br/>BM25 + Arabic normalisation<br/>+ colloquial synonyms]
    RET -->|reviewed passages| G[Gemini 3.5 Flash-Lite<br/>system prompt]
    G --> V{Citation check<br/>IDs must exist · no links}
    V -- invalid --> NE[Safe reply:<br/>no verified source]
    V -- valid --> R[Split answer / sources]
    NE --> R
    R -->|reply + sources| FE
    FE -->|thinking → live typing| U
    FE <-->|chats · quiz profile| LS[(Browser localStorage)]
```

1. **Local answers first.** Greetings, the four pathways, subject tables, and the system overview are answered
   directly from reviewed data, with no model call.
2. **Retrieval.** Otherwise the question is matched against **41 reviewed passages** with BM25. Arabic text is
   normalised (أ/إ/آ → ا, ة → ه, light prefix stripping such as *ال / وال / بال*), and Egyptian colloquial
   words are mapped to the corpus vocabulary (*تانيه → الثاني، ببلاش → مجاني، عيت → عذر*).
3. **Generation.** Gemini receives the question, the passages, recent conversation, long-term memory and the
   quiz profile, under a system prompt that forbids facts without evidence.
4. **Fallback.** If the model call fails for any reason (quota, timeout, outage), the server answers from
   the best reviewed passage instead, and the reply is flagged `degraded` so the UI can say so.
5. **Verification.** Every citation must point to a passage that was actually retrieved, and the model may not
   output links. If the check fails, the student gets an honest "no verified source" reply instead.
6. **Presentation.** The backend separates the clean answer from its sources; the UI shows thinking steps,
   types the reply out, then lists the sources.

---

## Responsible AI by design

| Principle | How Masari applies it |
|---|---|
| **Grounded, never guessing** | Facts only from reviewed passages; citation IDs are verified server-side; the prompt forbids "probably / usually" claims. |
| **Human stays in control** | The quiz is rule-based and transparent; the bot never chooses a pathway or predicts success. |
| **Transparency** | The start screen says which parts use AI and which use written rules, what the answers are based on, and that the final decision is the family's. The result page explains its own order («ليه طلعلي المسارات دي؟»). |
| **Honest provenance** | Each source shows whether it is the official text or a media report, plus its review date. |
| **Privacy** | No accounts and no names. Chats live only in the user's browser. Only the question and short context are sent to the model. |
| **Safety** | Prompt-injection guard (inputs are data, not instructions), per-client rate limit, server-side lookup of quiz questions by ID. |
| **Accessibility** | Arabic RTL and an English LTR interface, full keyboard use (arrow keys, Home and End move between the tabs; the phone sidebar keeps focus inside it), visible focus, ARIA live regions, and reduced-motion support. axe-core: 0 critical and 0 serious issues in both languages; tested by a team member with the NVDA screen reader. |

## What Masari does not do

- **It does not choose a pathway** for the student, and it does not say one pathway is better than another.
  The interest result is a starting point for a conversation; the decision belongs to the student and their family.
- **It does not predict** grades, success, total scores, university admission or careers.
- **It does not replace** the school counsellor or the Ministry of Education. It points to them when it has no
  reviewed source.
- **It does not answer from the model's general knowledge.** Facts come only from the reviewed passages; when
  none fits, it says so instead of guessing.
- **There is no official Egyptian link** between interest results (Holland/RIASEC) and the pathways; Masari's
  suggestion is a documented rule of this project, not a Ministry rule.
- **It keeps no accounts and no personal data on the server.** Chats, notes and quiz results stay in the browser.
- **Its user tests are small.** Five testers took part (two secondary-school students, two parents and a school
  counsellor; mean SUS 85, task success 96%). Testers were not recruited for disabilities, so the results cannot
  speak for those groups.
- **Its 18 interest questions are short and specific.** They come from a published short form (18REST): the
  hands-on questions are about operating and repairing machines and measuring areas, and the organising
  questions about rules and filing. In user tests, a student heading for engineering who did not enjoy the
  machine questions got Engineering last, and a business student got Medicine first. We did not change the
  questions or the pathway table to "fix" this, because that would leave the published source; instead the
  result page explains its order («ليه طلعلي المسارات دي؟») and says this limit plainly.
- **It covers the Egyptian Baccalaureate only.** It can say how the Baccalaureate differs from Thanaweya Amma, as
  its sources state, but it is not a guide to other school systems.

---

## Quick start

**Requirements:** Python 3.12+ and (optionally) a free Google AI Studio API key.

### Windows (PowerShell)

```powershell
git clone https://github.com/HemmatHamdi/Mind-Machine.git
cd Mind-Machine\backend
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
Copy-Item .env.example .env        # then edit .env (see below)
.\.venv\Scripts\python -m uvicorn main:app --reload
```

### macOS / Linux

```bash
git clone https://github.com/HemmatHamdi/Mind-Machine.git
cd Mind-Machine/backend
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env               # then edit .env (see below)
uvicorn main:app --reload
```

Open **<http://127.0.0.1:8000>**. No login is needed.

> **No API key?** The interests quiz, sources, subject tables, and greetings work without one.
> Set `MASARI_OFFLINE_DEMO=true` to also answer chat questions by quoting the reviewed passages directly.

---

## Configuration

All settings live in `backend/.env` (ignored by git, so **never commit your key**):

| Variable | Default | Purpose |
|---|---|---|
| `GEMINI_API_KEY` | (empty) | Your Google AI Studio key |
| `GEMINI_EXECUTION_APPROVED` | `false` | Set `true` to allow model calls |
| `GEMINI_FREE_PLAN_CONFIRMED` | `false` | Set `true` after confirming the key's project is on the **free tier** (`false` blocks calls) |
| `MASARI_OFFLINE_DEMO` | `false` | `true` = answer from local passages without any model |
| `MASARI_FEEDBACK_LOG` | `backend/data/feedback/feedback.jsonl` | Where anonymous ratings are saved (git-ignored) |
| `CHAT_RATE_LIMIT_REQUESTS` | `10` | Chat requests allowed per client… |
| `CHAT_RATE_LIMIT_WINDOW_SECONDS` | `60` | …per this many seconds |

Optional: to collect the anonymous quiz feedback in a Google Sheet, put your Apps Script web-app URL in
`frontend/config.js` (`FEEDBACK_URL`). To also get the 👍/👎 ratings and their reasons in the Sheet, deploy
[`docs/apps-script/Ratings.gs`](docs/apps-script/Ratings.gs) as a web app (steps at the top of the file) and put
its URL in `RATINGS_URL`. Unsent ratings wait in the browser and are retried on the next visit.

---

## Milestone 4 walkthrough

1. Open **اهتماماتك**, finish the assessment with fictional answers, then edit an answer
   or double the importance of an interest. **Undo** restores the previous result and the
   profile used by chat. Skipped questions do not count towards the interest average.
2. Open **المصادر** to compare two pathways with the decree reference. In **اسأل مساري**,
   use the shared-device option for a temporary session. The draft remains available after a failed send.

For a keyless review of the runnable prototype, set `MASARI_OFFLINE_DEMO=true`.
This exercises the local knowledge and recovery paths. A hosted Gemini evaluation
requires the approved Gemini key and settings above.

## Testing

```powershell
cd backend
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

**298 tests** cover the API, rate limiting, the Gemini adapter (fully faked, so no network is used),
citation checks, source splitting, memory and profile handling, the quiz helper, the quota-exhausted
fallback, and RIASEC scoring.

`tests/retrieval_cases.py` holds **50 real-style student questions** (colloquial, misspelled, missing *ال*)
that must each find the right passage, plus **10 off-topic questions** that must find none. If anyone changes
retrieval and breaks a case, the tests fail.

### Evaluation harness

`eval/run_eval.py` runs the fixed **36-prompt test set** (`eval/test_set.csv`, the same IDs as the Week 6–7
test-set workbook) against a running server, saves every reply, source and response time, and computes the
metrics that can be measured automatically (response time, errors, and edit-response accuracy, AQ3).
Human-judged metrics (pass/partial/fail, groundedness AQ1, Arabic quality AQ4) are labelled in the saved CSV
and then scored. It uses only the Python standard library.

```powershell
python eval/run_eval.py                                   # against http://127.0.0.1:8000
python eval/run_eval.py --base https://massari.up.railway.app
python eval/run_eval.py --score eval/results/run_<time>.csv   # after labelling
```

Runs are kept in `eval/results/` so before-and-after results can be compared.

---

## API

| Method | Path | Description |
|---|---|---|
| `GET` | `/` | The web app |
| `GET` | `/health` | Health check |
| `POST` | `/chat` | `{message, history?, memory?, profile?, mode?, context?}` → `{reply, sources[], degraded}` |
| `GET` | `/pathways/compare` | Subject table that compares the four pathways |
| `GET` | `/riasec/items` | The 18 questions, answer scale, and pathway rules |
| `POST` | `/riasec/score` | `{answers}` → scores, ranking, and pathway suggestion (no AI) |
| `GET` | `/sources` | All reviewed passages with provenance |
| `POST` | `/feedback` | Anonymous rating `{kind, rating, reason?, reply?, top?, lang}` saved to a JSON-lines log |
| `GET` | `/docs` | Interactive OpenAPI docs |

`mode: "quiz_helper"` with `context: {page, question_id}` powers the floating helper; the server looks the
question up by its ID. `mode: "simplify"` rewrites a reply in simpler words, and `mode: "explain_result"`
explains the student's interests result from their answers.

---

## Project structure

```
Mind-Machine/
├── backend/
│   ├── main.py              # FastAPI app: routes, chat flow, quiz helper
│   ├── gemini_adapter.py    # Gemini call, system prompts, history/memory/profile handling
│   ├── knowledge.py         # Reviewed corpus, Arabic normalisation, BM25 retrieval, citation check
│   ├── guide.py             # Local answers, subject table, pathway aliases, source register
│   ├── reply_format.py      # Splits a reply into clean text + structured sources
│   ├── riasec.py            # 18 RIASEC items and rule-based scoring
│   ├── pathway_fit.py       # Holland-based pathway suggestion
│   ├── explain.py           # Plain facts for «ليه طلعلي المسارات دي؟» (re-scored on the server)
│   ├── security.py          # Per-client rate limiting (no login)
│   ├── data/
│   │   ├── baccalaureate.json   # Expanded reviewed corpus (Decree 150/2026, laws, Ministry pages)
│   │   ├── knowledge.json       # Ministry-attributed FAQ summaries
│   │   ├── pathway_rules.json   # RIASEC → pathway rules
│   │   ├── riasec_source.json   # Questionnaire provenance
│   │   └── research_notes/      # Arabic transcriptions and verification notes
│   ├── tests/               # 298 tests, incl. retrieval_cases.py
│   ├── requirements.txt
│   └── .env.example
├── eval/                    # 36-prompt evaluation harness and saved runs
├── frontend/
│   ├── index.html           # Tabs: Interests · Ask Masari · Sources, plus the floating helper
│   ├── app.js               # Quiz, chat, memory, helper, thinking and typing
│   ├── style.css
│   ├── render-reply.js      # Safe Markdown rendering of replies
│   ├── config.js            # Optional feedback and ratings endpoints
│   └── logo*.svg / user-avatar.svg
└── docs/
    ├── apps-script/         # Google Sheet script for the ratings
    ├── assets/              # Logo and character artwork
    ├── screenshots/         # Images used in this README
    ├── sources/             # Decree 150/2026 (scanned Gazette copy)
    └── week-02 … week-08-09 # Course deliverables (see below)
```

---

## Course deliverables (docs)

| Milestone | Contents |
|---|---|
| [Week 2](docs/week-02) | Problem framing and research (`Week 02.pdf/.docx`), Claude and Gemini exploration notes |
| [Week 3](docs/week-03) | `Week 03.pdf/.docx` |
| [Week 4](docs/week-04) | `Week 04.pdf/.docx` |
| [Week 5](docs/week-05) | Architecture report, [diagrams](docs/week-05/diagrams) (Mermaid), demo video, Shneiderman's 8 Golden Rules checklist, prompt log |
| [Weeks 6–7](docs/week-06-07) | Design pack, accessibility plan, test set, prompt log, onboarding storyboard and journey maps, feature choice board |
| [Weeks 8–9](docs/week-08-09) | Test results (evaluation runs, metrics, Choice Board, accessibility and NVDA checks, the user test T1-T5: SUS 85, task success 96%, and the team's label review), fix log (with the user-test results and the top 3 fixes), accessibility pass, feature evidence and prompt log (OpenCode, Claude Code and Codex) |
| [Sources](docs/sources) | Scanned copy of Decree 150/2026 used to verify the corpus |

More detail on how each source was reviewed is in [`backend/README.md`](backend/README.md) and
[`backend/data/research_notes`](backend/data/research_notes).

---

## Sources and disclaimer

Masari is an **academic prototype** for a Human-Centred AI course. Its answers come from a curated set of
reviewed passages: the official Gazette text of **Decree 150/2026**, **Law 169/2025**, Ministry of Education
pages, and Ministry-attributed news reports (clearly marked as such). It is a **guidance aid, not a legal
authority**. Students should always confirm their individual case with their school or counsellor.
Do not enter real personal data.

<div align="center">
<img src="docs/assets/logo-meem.png" alt="" width="48"><br>
<sub>Made with care by the <b>Mind & Machine</b> team.</sub>
</div>

## Deploy on Railway

Connect the team GitHub repository to a Railway service and select the branch
containing the root Dockerfile and railway.toml. Leave Root Directory at the
repository root. The image installs the backend dependencies and serves the
frontend and API together. Railway supplies PORT.

For local-source demo answers, set MASARI_OFFLINE_DEMO=true in service Variables.
For live Gemini, set MASARI_OFFLINE_DEMO=false, GEMINI_EXECUTION_APPROVED=true
and add GEMINI_API_KEY as a private variable. Set GEMINI_FREE_PLAN_CONFIRMED=true
only after confirming the key belongs to a free-tier project.

Deploy, generate a public domain in service networking, and open /health
(expected: {"status":"ok"}). Then open / and try the assessment and chat.
