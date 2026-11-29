"""Authenticated chat API; generation is disabled unless explicitly injected."""

import time
from collections.abc import Callable
from typing import Protocol

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from guidance import deterministic_reply, pathway_choice_response
from knowledge import KnowledgeBase
from security import ChatSecurity
from pathway_fit import RULES as PATHWAY_RULES, suggest
from riasec import ITEMS, SCALE, SOURCE, TYPES, score

load_dotenv()

MAX_MESSAGE_LENGTH = 4_000
AI_UNAVAILABLE_MESSAGE = (
    "AI generation is currently unavailable because no AI service is configured."
)


class ChatGenerator(Protocol):
    async def generate(self, message: str, history: list[dict[str, str]]) -> str: ...


class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    text: str = Field(min_length=1, max_length=1_200)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=MAX_MESSAGE_LENGTH)
    history: list[ChatTurn] = Field(default_factory=list, max_length=10)

    @field_validator("message")
    @classmethod
    def reject_whitespace_only(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("message must not be empty")
        return value.strip()


STATIC_DIR = Path(__file__).resolve().parents[1] / "frontend" / "current"


class ScoreRequest(BaseModel):
    answers: dict[str, int] = Field(default_factory=dict, max_length=len(ITEMS))


def create_app(
    *, clock: Callable[[], float] = time.monotonic,
    generator: ChatGenerator | None = None,
) -> FastAPI:
    app = FastAPI(
        title="Masari Chat API",
        description=(
            "Authenticated chat endpoint with per-user limits. Generation requires "
            "the explicitly enabled evidence-grounded entrypoint."
        ),
        version="1.0.0",
    )
    security = ChatSecurity(clock=clock)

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
    async def chat(request: ChatRequest) -> dict:
        history = [turn.model_dump() for turn in request.history]
        choice_response = pathway_choice_response(request.message, history)
        if choice_response is not None:
            return choice_response
        local_reply = deterministic_reply(request.message, knowledge)
        if local_reply is not None:
            return {"reply": local_reply}
        if generator is None:
            raise HTTPException(status_code=503, detail=AI_UNAVAILABLE_MESSAGE)
        try:
            return {"reply": await generator.generate(request.message, history)}
        except Exception:
            # Never expose client errors, submitted text, or credentials.
            raise HTTPException(
                status_code=503,
                detail="AI generation is temporarily unavailable. "
                       "Please check the model configuration and API quota.",
            ) from None

    knowledge = KnowledgeBase.load()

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
        return {"passages": [
            {"id": p["id"], "title": p["title"], "source_title": p["source"]["title"],
             "url": p["source"]["url"], "status": p["source"]["status"],
             "checked_on": p["checked_on"], "notice": p["source"].get("notice", "")}
            for p in knowledge.passages]}

    @app.get("/", include_in_schema=False)
    async def home():
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/questions", include_in_schema=False)
    async def questions():
        return FileResponse(STATIC_DIR / "questions.html")

    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    return app


app = create_app()
