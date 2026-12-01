"""Masari API: local guidance, interests and evidence-grounded Gemini chat."""

import os
import time
from collections.abc import Callable
from pathlib import Path
from typing import Protocol, Literal

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse

from pydantic import BaseModel, Field, field_validator

from fastapi.staticfiles import StaticFiles

from gemini_adapter import GeminiAdapter, GeminiUnavailable
from guide import SOURCE_REGISTER, local_reply, split_shopping_request
from knowledge import KnowledgeBase, NO_EVIDENCE_REPLY, cited_reply, grade_clarification
from security import ChatSecurity
from pathway_fit import RULES as PATHWAY_RULES, suggest
from riasec import ITEMS, SCALE, SOURCE, TYPES, score

load_dotenv(Path(__file__).with_name(".env"), encoding="utf-8-sig")

MAX_MESSAGE_LENGTH = 4_000
AI_UNAVAILABLE_MESSAGE = (
    "AI generation is currently unavailable because no AI service is configured."
)

class ChatGenerator(Protocol):
    async def generate(self, message: str) -> str: ...


class HistoryItem(BaseModel):
    role: Literal["user", "assistant"]
    text: str = Field(min_length=1, max_length=600)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=MAX_MESSAGE_LENGTH)
    history: list[HistoryItem] = Field(default_factory=list, max_length=3)

    @field_validator("message")
    @classmethod
    def reject_whitespace_only(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("message must not be empty")
        return value.strip()


STATIC_DIR = Path(__file__).with_name("static")


class ScoreRequest(BaseModel):
    answers: dict[str, int] = Field(default_factory=dict, max_length=len(ITEMS))


def create_app(
    *, clock: Callable[[], float] = time.monotonic,
    generator: ChatGenerator | None = None,
    client_factory: Callable | None = None,
    knowledge: KnowledgeBase | None = None,
) -> FastAPI:
    app = FastAPI(
        title="Masari Chat API",
        description="Local educational guidance, RIASEC and source-grounded chat.",
        version="1.0.0",
    )
    security = ChatSecurity(clock=clock)
    knowledge = knowledge if knowledge is not None else KnowledgeBase.load()
    offline = os.getenv("MASARI_OFFLINE_DEMO", "").lower() == "true"
    key = (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or "").strip()
    if (generator is None and not offline and key
            and os.getenv("GEMINI_EXECUTION_APPROVED") == "true"
            and os.getenv("GEMINI_FREE_PLAN_CONFIRMED", "true").strip().lower() == "true"):
        generator = GeminiAdapter(api_key=key, knowledge=knowledge,
                                  **({"client_factory": client_factory} if client_factory else {}))

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/config")
    async def config() -> dict[str, bool]:
        return {"demo_no_login": security.demo_no_login}

    @app.middleware("http")
    async def protect_chat(request, call_next):
        # Authenticate and reserve a per-user slot before parsing the body,
        # including malformed JSON. Never trust a client-supplied user/IP header.
        path = request.scope["path"]
        root_path = request.scope.get("root_path", "").rstrip("/")
        if root_path and path.startswith(root_path + "/"):
            path = path[len(root_path):]
        if request.method == "POST" and path.rstrip("/") == "/chat":
            try:
                await security.check_request(request)
            except HTTPException as exc:
                return JSONResponse(
                    status_code=exc.status_code,
                    content={"detail": exc.detail},
                    headers={**(exc.headers or {}), "Cache-Control": "no-store"},
                )
            response = await call_next(request)
            response.headers["Cache-Control"] = "no-store"
            return response
        return await call_next(request)

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(request, exc: RequestValidationError):
        # Never echo submitted message text in validation responses.
        return JSONResponse(
            status_code=422,
            content={
                "detail": [
                    {"loc": list(error["loc"]), "msg": error["msg"], "type": error["type"]}
                    for error in exc.errors()
                ]
            },
        )

    # Preserve route-level defense in depth and HTTP Basic documentation.
    # Request state prevents a second password check or quota reservation.
    @app.post(
        "/chat",
        dependencies=[Depends(security.scheme), Depends(security.check_request)],
        responses={
            401: {"description": "Invalid or missing credentials."},
            429: {"description": "Per-user request limit reached. See Retry-After."},
            503: {"description": AI_UNAVAILABLE_MESSAGE},
        },
    )
    async def chat(request: ChatRequest) -> dict[str, str]:
        question, notice = split_shopping_request(request.message)
        if not question:
            return {"reply": notice}
        reply = local_reply(question)
        if reply is None and not request.history:
            reply = grade_clarification(question)
        if reply is None and offline:
            passages = await knowledge.chat_evidence_async(question)
            if passages:
                best = passages[0]
                reply = "(عرض محلي بدون ذكاء اصطناعي)\n" + cited_reply(
                    f"{best['text']} [{best['id']}]", [best])
            else:
                reply = NO_EVIDENCE_REPLY
        if reply is None:
            if generator is None:
                raise HTTPException(status_code=503, detail=AI_UNAVAILABLE_MESSAGE)
            try:
                if isinstance(generator, GeminiAdapter):
                    reply = await generator.generate(
                        question, history=[item.model_dump() for item in request.history])
                else:
                    reply = await generator.generate(question)
            except GeminiUnavailable as exc:
                raise HTTPException(status_code=exc.status, detail=exc.detail) from None
            except Exception:
                raise HTTPException(status_code=503, detail=GeminiUnavailable.detail) from None
        return {"reply": reply + ("\n\n" + notice if notice else "")}

    @app.get("/riasec/items")
    async def riasec_items() -> dict:
        return {"items": ITEMS, "scale": SCALE, "types": TYPES, "source": SOURCE,
                "pathway_rules": PATHWAY_RULES}

    @app.post("/riasec/score")
    async def riasec_score(request: ScoreRequest) -> dict:
        """Documented rules, no model. Same answers always give the same result."""
        try:
            result = score(request.answers)
            result["holland_suggestion"] = suggest(result["ranking"])
            return result
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error

    @app.get("/sources")
    async def sources() -> dict:
        return {"pathway_register": SOURCE_REGISTER, "passages": [
            {"id": p["id"], "title": p["title"], "source_title": p["source"]["title"],
             "url": p["source"]["url"], "status": p["source"]["status"],
             "checked_on": p["checked_on"], "notice": p["source"].get("notice", "")}
            for p in knowledge.passages]}

    @app.get("/", include_in_schema=False)
    async def home():
        return FileResponse(STATIC_DIR / "index.html")

    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    return app


app = create_app()
