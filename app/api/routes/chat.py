import logging
import uuid

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from app.core.config import get_settings
from app.db.session import get_session_factory
from app.llm.providers import get_chat_model
from app.schemas.chat import ChatRequest, ChatResponse
from app.services import conversation_service
from app.utils.sse import sse_event

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/chat", tags=["chat"])

SYSTEM_PROMPT = (
    "Tum ek madadgar AI assistant ho. User jis zaban mein poochhe usi mein jawab do. "
    "Jawab Markdown format mein do, aur code hamesha language ke sath code block mein likho."
)


def _prepare_turn(conversation_id: uuid.UUID | None, user_text: str):
    """Conversation load/create karta hai, user message save karta hai, aur LLM history banata hai."""
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        if conversation_id is None:
            conv = conversation_service.create_conversation(
                db, title=conversation_service.make_title(user_text)
            )
        else:
            conv = conversation_service.get_conversation(db, conversation_id)
            if not conv:
                raise HTTPException(status_code=404, detail="Conversation nahi mili")

        conversation_service.add_message(db, conv.id, role="user", content=user_text)
        recent = conversation_service.get_recent_messages(db, conv.id, limit=20)

        lc_messages = [SystemMessage(content=SYSTEM_PROMPT)]
        for msg in recent:
            if msg.role == "user":
                lc_messages.append(HumanMessage(content=msg.content))
            elif msg.role == "assistant":
                lc_messages.append(AIMessage(content=msg.content))

        return conv.id, conv.title, lc_messages


def _save_assistant_reply(conversation_id: uuid.UUID, content: str, model_name: str):
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        conversation_service.add_message(
            db,
            conversation_id=conversation_id,
            role="assistant",
            content=content,
            model=model_name,
        )


@router.post("", response_model=ChatResponse)
def chat(payload: ChatRequest):
    settings = get_settings()
    conv_id, _, lc_messages = _prepare_turn(payload.conversation_id, payload.message)

    try:
        result = get_chat_model().invoke(lc_messages)
    except Exception as exc:
        logger.exception("LLM call failed")
        raise HTTPException(status_code=502, detail=f"LLM provider se jawab nahi aaya: {exc}")

    reply = result.content if isinstance(result.content, str) else str(result.content)
    _save_assistant_reply(conv_id, reply, settings.GROQ_MODEL)
    return ChatResponse(reply=reply, model=settings.GROQ_MODEL, conversation_id=conv_id)


@router.post("/stream")
async def chat_stream(payload: ChatRequest):
    settings = get_settings()
    conv_id, conv_title, lc_messages = _prepare_turn(
        payload.conversation_id, payload.message
    )

    async def event_generator():
        full_reply: list[str] = []
        try:
            # Frontend ko foran conversation_id aur title bhej dein
            yield sse_event({
                "type": "meta",
                "conversation_id": str(conv_id),
                "title": conv_title,
            })

            model = get_chat_model()
            async for chunk in model.astream(lc_messages):
                text = chunk.content if isinstance(chunk.content, str) else ""
                if text:
                    full_reply.append(text)
                    yield sse_event({"type": "token", "content": text})

            reply_text = "".join(full_reply)
            if reply_text:
                _save_assistant_reply(conv_id, reply_text, settings.GROQ_MODEL)

            yield sse_event({"type": "done"})
        except Exception:
            logger.exception("Streaming failed")
            yield sse_event({"type": "error", "message": "Jawab generate karne mein masla aaya."})

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "X-Accel-Buffering": "no",
        },
    )