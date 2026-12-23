import logging

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from langchain_core.messages import HumanMessage, SystemMessage

from app.core.config import get_settings
from app.llm.providers import get_chat_model
from app.schemas.chat import ChatRequest, ChatResponse
from app.utils.sse import sse_event

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/chat", tags=["chat"])

SYSTEM_PROMPT = (
    "Tum ek madadgar AI assistant ho. User jis zaban mein poochhe usi mein jawab do. "
    "Jawab Markdown format mein do, aur code hamesha language ke sath code block mein likho."
)


def _build_messages(user_text: str):
    return [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=user_text),
    ]


@router.post("", response_model=ChatResponse)
def chat(payload: ChatRequest):
    settings = get_settings()
    try:
        result = get_chat_model().invoke(_build_messages(payload.message))
    except Exception as exc:
        logger.exception("LLM call failed")
        raise HTTPException(status_code=502, detail=f"LLM provider se jawab nahi aaya: {exc}")

    reply = result.content if isinstance(result.content, str) else str(result.content)
    return ChatResponse(reply=reply, model=settings.GROQ_MODEL)


@router.post("/stream")
async def chat_stream(payload: ChatRequest):
    async def event_generator():
        try:
            model = get_chat_model()
            async for chunk in model.astream(_build_messages(payload.message)):
                text = chunk.content if isinstance(chunk.content, str) else ""
                if text:
                    yield sse_event({"type": "token", "content": text})
            yield sse_event({"type": "done"})
        except Exception:
            logger.exception("Streaming failed")
            yield sse_event({"type": "error", "message": "Jawab generate karne mein masla aaya."})

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "X-Accel-Buffering": "no",  # proxy buffering band karta hai
        },
    )