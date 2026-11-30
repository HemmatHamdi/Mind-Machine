# Masari — Egyptian Baccalaureate guide

## Project Structure

This project is now organized into a professional separation between the **backend**
(Python/FastAPI) and the **frontend** (static HTML/CSS/JS UI).

```
Mind-Machine/
  .gitignore
  README.md                    # This file
  .env.example                 # Example env (Gemini keys, demo mode)
  /frontend/                   # --- Frontend (static UI files) ---
    index.html
    style.css
    app.js
    marked.js
    render-reply.js
  /backend/                    # --- Backend (Python package) ---
    __init__.py                # Makes backend a proper Python package
    main.py                    # FastAPI entry point (serves /static from ../frontend)
    config.py                  # Settings/environment loading
    api/                       # API routes (v1/ versioned)
      __init__.py
      v1/                      # Versioned API endpoints
        __init__.py
        chat.py                # Chat endpoint logic
    core/                      # Core functionality
      __init__.py
      security.py              # Authentication and request validation
      exceptions.py            # Custom exceptions
    models/                    # Pydantic data models
      __init__.py
      chat.py                  # Chat request/response models
    services/                  # Business logic services
      __init__.py
      chat_service.py          # Chat orchestration
      knowledge_service.py     # Knowledge base operations
    utils/                     # Utilities and helpers
      __init__.py
      helpers.py
    data/                      # Data files (JSON, source records)
      baccalaureate.json       # Expanded 34-passage corpus (3 sources verified, 7 reviewed)
      knowledge.json           # Original 7 Maspero FAQ passages
      pathway_rules.json       # Coordination and transfer rules
      riasec_source.json       # RIASEC major/source mapping
    knowledge/                 # Knowledge base logic
      __init__.py
      retriever.py             # BM25 retrieval + curated aliases
      aliases.py               # Curated short-question aliases
    gemini_adapter.py          # Google-genai adapter (2.34 interactions.create)
    guide.py                   # Local replies, source register S1–S5, pathway evidence
    pathway_fit.py             # Pathway-change and track-transition rules
    tests/                     # Tests package
      __init__.py
      test_baccalaureate.py    # 59 retrieval & attribution tests
      test_gemini_adapter.py # Gemini adapter tests
      test_knowledge.py        # KnowledgeBase hygiene tests
      test_main.py             # FastAPI endpoint & /sources tests
      test_riasec.py           # RIASEC assessment tests
      test_security.py         # Security/rate-limit tests
    /data/                     # (alias for backward compatibility; same as backend/data/)
      baccalaureate.json
      knowledge.json
      pathway_rules.json
      riasec_source.json
  /docs/                       # Project documentation and research notes
    /research_notes/           # Arabic decree transcriptions & analysis
      decree_150_2026.md       # Full Gazette scan transcription (11 articles + 2 tables)
      decree_150_2026_corpus_map.md  # Passage mapping & dedup log
      decree_150_2026_signed_page5.jpeg  # Signed page 5 image
      curriculum.md            # Curriculum research notes
      guidance.md              # Guidance/admission findings
```

## Run on Windows (PowerShell)

```powershell
cd Mind-Machine
# Create backend venv and install deps
cd backend
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python create_chat_user.py --username demo
.\.venv\Scripts\python -m uvicorn main:app --host 127.0.0.1 --port 8000 --workers 1
```

Open <http://127.0.0.1:8000/>. Use the demo account (`demo` / `test-password`); the
assessment and `/health` do not need a login or a Gemini key. Chat answers are
evidence-grounded via the expanded Baccalaureate corpus (33 passages across 11 sources).

For model answers, set `GEMINI_API_KEY`, `GEMINI_EXECUTION_APPROVED=true` and
`GEMINI_FREE_PLAN_CONFIRMED=true` in `backend/.env` and restart uvicorn.
Try **مواد المسارات** for a local reply without AI.

For an offline demonstration, set `MASARI_OFFLINE_DEMO=true` in `.env` or pass it as
an environment variable when running uvicorn.

## Repository Layout

- **`frontend/`** — Static UI files (HTML/CSS/JS). Served by FastAPI at `/static`.
- **`backend/`** — Python package containing all server logic, knowledge base,
  Gemini adapter, RIASEC assessment, security, and pathway rules.
- **`docs/`** — Research notes, architecture diagrams, milestone documentation
  (Week 2–7 deliverables).
- **`data/`** (root) — Legacy/data directory; the canonical corpus lives in
  `backend/data/baccalaureate.json` (34 passages, 11 sources).
- **` .gitignore `** — Ignores `.venv/`, `.env`, and any temporary files.

## Key Changes (since initial commit)

- Frontend static files moved from `backend/static/` to `frontend/` at project root.
- Backend restructured into a proper Python package with subpackages:
  `api/`, `core/`, `models/`, `services/`, `utils/`, `knowledge/`, `tests/`.
- Decree 150/2026 fully integrated: `verified` source, 2 new table passages
  (`BAC_GRADE2_TABLE`, `BAC_GRADE3_TABLE`), fee cap and November report documented.
- Pass mark caveat: decree confirms only religion 70%; no general pass mark.
- Fee structure: free first chance; 200 EGP/subject second chance (Decree 150);
  400 EGP/subject cap (Law 169/2025); November 2026 report flags conflict.
- 195 tests pass (1 skipped Windows symlink).