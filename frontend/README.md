# Frontend files

- `current/` contains the active chat and the interest-exploration page. FastAPI
  serves `index.html` at `/`, `questions.html` at `/questions`, and their assets
  under `/static/`.
- `legacy_masari/` preserves the earlier `Backend_masari` interface.
- `legacy_chat/` preserves the simple chat interface from PR #10.

The active interface was redesigned into a conversational chat and a separate
card-based question flow. The old interfaces in the `legacy_*` folders remain
unchanged for reference; they are not served and add no backend routes or
dependencies.
