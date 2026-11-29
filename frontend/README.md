# Frontend files

- `current/` contains the active chat and interest-exploration views. FastAPI
  serves both from `index.html` at `/`, with assets under `/static/`.
- `legacy_masari/` preserves the earlier `Backend_masari` interface.
- `legacy_chat/` preserves the simple chat interface from PR #10.

The active interface is a conversational chat with a separate card-based view
for questions. Switching views stays at `/` in the same tab. The old interfaces
in the `legacy_*` folders remain unchanged for reference; they are not served.
