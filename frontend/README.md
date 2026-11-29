# Frontend files

- `current/` is the active interface. The FastAPI app serves `index.html` at `/`
  and its JavaScript/CSS at `/static/`.
- `legacy_masari/` preserves the earlier `Backend_masari` interface.
- `legacy_chat/` preserves the simple chat interface from PR #10.

The UI source files were moved or copied byte-for-byte; their contents were not
edited. Only `current/` is served. The two legacy folders are kept as references
and do not add backend routes or dependencies.
