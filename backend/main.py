"""Masari API: local guidance, interests and evidence-grounded Gemini chat."""

import json
import logging
import os
import time
from datetime import datetime, timezone
from collections.abc import Callable
from pathlib import Path
from typing import Annotated, Literal, Protocol

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse

from pydantic import BaseModel, Field, field_validator

from fastapi.staticfiles import StaticFiles

from gemini_adapter import GeminiAdapter, GeminiUnavailable
from guide import (guide_boundary, subject_comparison, SOURCE_NOTE, SOURCE_REGISTER, local_reply, small_talk_reply,
                   split_shopping_request)
from reply_format import split_sources
from knowledge import KnowledgeBase, NO_EVIDENCE_REPLY, NO_EVIDENCE_REPLY_EN, cited_reply
from security import ChatSecurity
from pathway_fit import RULES as PATHWAY_RULES, suggest
from riasec import ITEMS, SCALE, SOURCE, TYPES, score
from explain import build_facts, fallback_text, notes_text

load_dotenv(Path(__file__).with_name(".env"), encoding="utf-8-sig")
logger = logging.getLogger("masari")
# Anonymous ratings (no question text). Git-ignored; override with MASARI_FEEDBACK_LOG.
FEEDBACK_LOG = Path(os.getenv("MASARI_FEEDBACK_LOG", Path(__file__).with_name("data") / "feedback" / "feedback.jsonl"))

MAX_MESSAGE_LENGTH = 4_000
AI_UNAVAILABLE_MESSAGE = (
    "AI generation is currently unavailable because no AI service is configured."
)


class ChatGenerator(Protocol):
    async def generate(self, message: str, history: list[dict] | None = None,
                       profile: dict | None = None,
                       memory: list[dict] | None = None, *,
                       helper: dict | None = None, lang: str = "ar",
                       simplify: bool = False, explain: dict | None = None) -> str: ...


class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    text: str = Field(max_length=MAX_MESSAGE_LENGTH * 3)


ShortText = Annotated[str, Field(max_length=80)]


class ChatProfile(BaseModel):
    """Latest interests-quiz result, kept in the user's browser and sent for personalisation."""
    interests: list[ShortText] = Field(default_factory=list, max_length=3)
    suggested_paths: list[ShortText] = Field(default_factory=list, max_length=4)
    chosen_path: ShortText = ""


class MemoryItem(BaseModel):
    """Something the user asked in an earlier chat on this device (kept in their browser)."""
    date: str = Field(default="", max_length=20)
    text: str = Field(max_length=400)
    reply: str = Field(default="", max_length=400)


class FeedbackItem(BaseModel):
    """Anonymous rating of a chat reply or of the quiz suggestion (no user question text)."""
    kind: Literal["reply", "result"]
    rating: str = Field(min_length=1, max_length=40)       # "up" / "down" or the fit answer
    reason: str = Field(default="", max_length=500)
    reply: str = Field(default="", max_length=600)         # excerpt of the bot reply being rated
    top: str = Field(default="", max_length=80)            # suggested pathway (result feedback)
    lang: Literal["ar", "en"] = "ar"


class HelperContext(BaseModel):
    """Where the floating helper was opened. Only IDs: the server looks the question up itself."""
    page: Literal["intro", "quiz", "result", "sources"] = "intro"
    question_id: str = Field(default="", max_length=20)


class ScoreRequest(BaseModel):
    answers: dict[str, int] = Field(default_factory=dict, max_length=len(ITEMS))
    skipped: list[str] = Field(default_factory=list, max_length=len(ITEMS))
    priority: str | None = Field(default=None, max_length=1)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=MAX_MESSAGE_LENGTH)
    # Optional earlier turns so the model can follow the conversation.
    history: list[ChatTurn] = Field(default_factory=list, max_length=20)
    profile: ChatProfile | None = None
    memory: list[MemoryItem] = Field(default_factory=list, max_length=30)
    # "quiz_helper" = the small floating assistant on the interests and sources pages.
    # "simplify" = rewrite one earlier reply (sent as message) in simpler words.
    # "explain_result" = explain the student's interests result (sent as their answers).
    mode: Literal["chat", "quiz_helper", "simplify", "explain_result"] = "chat"
    context: HelperContext | None = None
    result: ScoreRequest | None = None
    # Interface language: "en" asks the model to reply in English.
    lang: Literal["ar", "en"] = "ar"

    @field_validator("message")
    @classmethod
    def reject_whitespace_only(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("message must not be empty")
        return value.strip()


# Static files (frontend) are served from the project root /frontend/ folder
STATIC_DIR = Path(__file__).parent.parent / "frontend"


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
    notices_by_id = {"S1": SOURCE_NOTE, **{
        p["id"]: p["source"].get("notice", "") for p in knowledge.passages}}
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

    @app.middleware("http")
    async def protect_chat(request, call_next):
        # Reserve a per-client rate-limit slot before parsing the body,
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

    # Open access (no login). Route-level dependency is defense in depth;
    # request state prevents a second quota reservation.
    @app.post(
        "/chat",
        dependencies=[Depends(security.check_request)],
        responses={
            429: {"description": "Per-client request limit reached. See Retry-After."},
            503: {"description": AI_UNAVAILABLE_MESSAGE},
        },
    )
    async def chat(request: ChatRequest) -> dict:
        """Returns {"reply": clean answer text, "sources": [{title, url, host, note, checked_on}]}."""
        if request.mode == "simplify":
            return await simplify_reply(request)
        if request.mode == "explain_result":
            return await explain_reply(request)
        question, notice = split_shopping_request(request.message)
        if not question:
            return {"reply": notice, "sources": []}
        # English interface with a working model: the model answers in English; the fixed
        # local replies below are Arabic, so they are only used as an Arabic fallback.
        english = request.lang == "en" and generator is not None and not offline
        boundary = None if english else guide_boundary(question)
        if boundary:
            return {"reply": boundary, "sources": [], "degraded": False}
        if request.mode == "quiz_helper":
            return await helper_reply(request, question)
        reply = None if english else local_reply(question)
        degraded = False
        if reply is None and offline:
            reply = small_talk_reply(question)
            if reply is None:
                reply = evidence_only_reply(question)
                if reply != NO_EVIDENCE_REPLY:
                    reply = "(عرض محلي بدون ذكاء اصطناعي)\n" + reply
        if reply is None and generator is None:
            reply = small_talk_reply(question)
            if reply is None:
                raise HTTPException(status_code=503, detail=AI_UNAVAILABLE_MESSAGE)
        if reply is None:
            try:
                reply = await generator.generate(
                    question, [turn.model_dump() for turn in request.history],
                    request.profile.model_dump() if request.profile else None,
                    [item.model_dump() for item in request.memory], lang=request.lang)
            except Exception as exc:   # quota, timeout, outage, bad key...
                log_fallback(exc)
                reply, degraded = evidence_only_reply(question), True
        if request.lang == "en" and reply == NO_EVIDENCE_REPLY:
            reply = NO_EVIDENCE_REPLY_EN
        body, sources = split_sources(reply, notices_by_id)
        return {"reply": body + ("\n\n" + notice if notice else ""), "sources": sources,
                "degraded": degraded}

    def evidence_only_reply(question: str) -> str:
        """No-model answer: friendly small talk, else the best reviewed passage quoted as-is."""
        reply = small_talk_reply(question)
        if reply is not None:
            return reply
        passages = knowledge.chat_evidence(question)
        if not passages:
            return NO_EVIDENCE_REPLY
        best = passages[0]
        return cited_reply(f"{best['text']} [{best['id']}]", [best])

    def log_fallback(exc: Exception) -> None:
        # Status only: never log the question, the provider message or the key.
        status = getattr(exc, "status", None) or getattr(exc, "status_code", None) or "error"
        logger.warning("Gemini unavailable (%s); answering from reviewed sources instead.", status)

    async def helper_reply(request: ChatRequest, question: str) -> dict:
        """Floating helper: explains quiz questions and the sources list. No retrieval, no links."""
        ctx = helper_context(request.context)
        reply, degraded = None, False
        if generator is None or offline:
            reply = small_talk_reply(question) or offline_helper_reply(ctx)
        else:
            try:
                reply = await generator.generate(
                    question, [turn.model_dump() for turn in request.history],
                    request.profile.model_dump() if request.profile else None,
                    [item.model_dump() for item in request.memory], helper=ctx, lang=request.lang)
            except Exception as exc:
                log_fallback(exc)
                reply, degraded = small_talk_reply(question) or offline_helper_reply(ctx), True
        body, _ = split_sources(reply, notices_by_id)
        return {"reply": body, "sources": [], "degraded": degraded}

    async def explain_reply(request: ChatRequest) -> dict:
        """Explains the result page in plain words. Facts come from the same scoring rules."""
        if request.result is None:
            raise HTTPException(status_code=422, detail="The interests result is missing.")
        try:
            facts = build_facts(request.result.answers, request.result.skipped, request.result.priority)
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error
        if generator is None or offline:
            return {"reply": fallback_text(facts, request.lang), "sources": [], "degraded": generator is not None}
        try:
            reply = await generator.generate(request.message, lang=request.lang, explain=facts)
            if reply == NO_EVIDENCE_REPLY:   # the model added a link or an ID: use the plain facts
                return {"reply": fallback_text(facts, request.lang), "sources": [], "degraded": False}
            body, _ = split_sources(reply, notices_by_id)
            notes = notes_text(facts, request.lang)
            return {"reply": (notes + "\n\n" + body) if notes else body, "sources": [], "degraded": False}
        except Exception as exc:
            log_fallback(exc)
            return {"reply": fallback_text(facts, request.lang), "sources": [], "degraded": True}

    async def simplify_reply(request: ChatRequest) -> dict:
        """Rewrite an earlier reply in simpler words. Needs the model; adds no new facts."""
        unavailable = ("Simpler wording needs the AI service, which is not available right now."
                       if request.lang == "en" else
                       "التبسيط محتاج خدمة الذكاء الاصطناعي، ومش متاحة دلوقتي. جرّب تاني بعد شوية.")
        if generator is None or offline:
            raise HTTPException(status_code=503, detail=unavailable)
        try:
            reply = await generator.generate(request.message, lang=request.lang, simplify=True)
        except Exception as exc:
            log_fallback(exc)
            raise HTTPException(status_code=503, detail=unavailable) from None
        if reply == NO_EVIDENCE_REPLY:          # the rewrite tried to add links or citations
            raise HTTPException(status_code=503, detail=unavailable)
        body, _ = split_sources(reply, notices_by_id)
        return {"reply": body, "sources": [], "degraded": False}

    def helper_context(context: HelperContext | None) -> dict:
        context = context or HelperContext()
        ctx: dict = {"page": context.page, "total_questions": len(ITEMS)}
        for number, item in enumerate(ITEMS, start=1):
            if item["id"] == context.question_id:
                ctx["question"] = {"number": number, "ar": "تحب إنك " + item["ar"],
                                   "en": item["en"], "interest_area": TYPES[item["type"]]}
        if context.page == "sources":
            ctx["sources_overview"] = sources_overview()
        return ctx

    def sources_overview() -> str:
        lines = [SOURCE_REGISTER, "", "Reviewed passages and their status:"]
        for p in knowledge.passages:
            status = "verified (checked against the official text)" if p["source"]["status"] == "verified" \
                else "reviewed report (secondary/media copy, not the original decree)"
            lines.append(f"- {p['title']} — {p['source']['title']}: {status}")
        return "\n".join(lines)[:6000]

    def offline_helper_reply(ctx: dict) -> str:
        q = ctx.get("question")
        if q:
            return (f"السؤال رقم {q['number']} بيسألك: {q['ar']}\n\n"
                    f"يعني قد إيه النشاط ده بيعجبك لو جربته، حتى لو عمرك ما عملته قبل كده. "
                    f"السؤال ده بيقيس جانب «{q['interest_area']}» من اهتماماتك.\n\n"
                    "مفيش إجابة صح وغلط، جاوب بصراحة عن اللي بتحبه فعلًا، مش اللي شايف إنه المفروض.")
        return ("أنا هنا أساعدك تفهم أسئلة الاهتمامات والمصادر. "
                "افتح سؤال من الأسئلة واسألني عنه، وجاوب بصراحة عن اللي بتحبه فعلًا.")

    @app.get("/riasec/items")
    async def riasec_items() -> dict:
        return {"items": ITEMS, "scale": SCALE, "types": TYPES, "source": SOURCE,
                "pathway_rules": PATHWAY_RULES}

    @app.post("/riasec/score")
    async def riasec_score(request: ScoreRequest) -> dict:
        """Documented rules, no model. Same answers always give the same result."""
        try:
            result = score(request.answers, skipped=request.skipped, priority=request.priority)
            result["holland_suggestion"] = suggest(result["ranking"])
            if request.priority:
                # Lets the page say when the chosen priority, not the answers, changed the first pathway.
                base = score(request.answers, skipped=request.skipped)
                result["first_without_priority"] = suggest(base["ranking"])["nearest"][0]
            return result
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error

    @app.get("/pathways/compare")
    async def compare_pathways() -> dict:
        return subject_comparison()

    feedback_limit = ChatSecurity(clock=clock)   # its own per-client limit, separate from chat

    @app.post("/feedback", dependencies=[Depends(feedback_limit.check_request)])
    async def feedback(item: FeedbackItem) -> dict:
        """Store an anonymous rating for the team to review (HAI5/HAI6). One JSON line each."""
        record = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), **item.model_dump()}
        try:
            FEEDBACK_LOG.parent.mkdir(parents=True, exist_ok=True)
            with FEEDBACK_LOG.open("a", encoding="utf-8") as f:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
        except OSError:
            logger.warning("Could not write the feedback log.")
        logger.info("feedback %s %s reason=%s", item.kind, item.rating, bool(item.reason.strip()))
        return {"ok": True}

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
