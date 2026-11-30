# Masari — Egyptian Baccalaureate guide

Masari has one FastAPI server: **`backend/main.py`**. It serves the Arabic chat
page, the 18-question RIASEC interest assessment and the source register. Chat
uses **Gemini 3.5 Flash-Lite** (`gemini-3.5-flash-lite`) for evidence-grounded
answers. Introductions, subject tables and scope clarifications are local. The
retrieval corpus now includes 33 reviewed Baccalaureate passages covering
curriculum, assessment, exams, fees, track changes, inclusion and university
pathways, with per-source attribution and verification gaps documented in
[`backend/README.md`](backend/README.md).

## Run on Windows (PowerShell)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python create_chat_user.py --username demo
.\.venv\Scripts\python -m uvicorn main:app --host 127.0.0.1 --port 8000 --workers 1
```

Open <http://127.0.0.1:8000/>. Use the chat account you created; the assessment
and `/health` do not need a login or a Gemini key. For a local chat example,
ask **مواد المسارات**.

For model answers, set `GEMINI_API_KEY`, `GEMINI_EXECUTION_APPROVED=true` and
`GEMINI_FREE_PLAN_CONFIRMED=true` in the private `backend/.env` and restart the
same command. Try **متى لقاءات المرشد التعليمي في أولى ثانوي؟**. For an
offline demonstration, set `MASARI_OFFLINE_DEMO=true` instead.

See [backend setup, API, sources and testing](backend/README.md).
Week 2–7 documents, diagrams and recordings describe earlier project milestones.
