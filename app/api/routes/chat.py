from fastapi import APIRouter, HTTPException
from langchain_core.messages import HumanMessage, SystemMessage

from app.core.config import get_settings
from app.llm.providers import get_chat_model
from app.schemas.chat import ChatRequest, ChatResponse

router = APIRouter(prefix="/api/chat", tags=["chat"])

SYSTEM_PROMPT = "Tum ek madadgar AI assistant ho. User jis zaban mein poochhe usi mein jawab do."


@router.post("", response_model=ChatResponse)
def chat(payload: ChatRequest):
    settings = get_settings()
    try:
        model = get_chat_model()
        result = model.invoke([
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=payload.message),
        ])
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"LLM provider se jawab nahi aaya: {exc}",
        )

    reply = result.content if isinstance(result.content, str) else str(result.content)
    return ChatResponse(reply=reply, model=settings.GROQ_MODEL)