"""Chat API; generation is disabled unless explicitly injected."""

from typing import Protocol

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from guidance import deterministic_reply, pathway_choice_response
from knowledge import KnowledgeBase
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
    *, generator: ChatGenerator | None = None,
) -> FastAPI:
    app = FastAPI(
        title="Masari Chat API",
        description=(
            "A chat endpoint without application-level login or request quotas. "
            "Generation requires the explicitly enabled evidence-grounded entrypoint."
        ),
        version="1.0.0",
    )

    @app.middleware("http")
    async def no_store_chat(request, call_next):
        response = await call_next(request)
        path = request.scope["path"]
        root_path = request.scope.get("root_path", "").rstrip("/")
        if root_path and path.startswith(root_path + "/"):
            path = path[len(root_path):]
        if request.method == "POST" and path.rstrip("/") == "/chat":
            response.headers["Cache-Control"] = "no-store"
        return response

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

    @app.post(
        "/chat",
        responses={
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

    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    return app


app = create_app()
