from langchain_groq import ChatGroq

from app.core.config import get_settings


def get_chat_model(temperature: float = 0.7) -> ChatGroq:
    settings = get_settings()
    return ChatGroq(
        model=settings.GROQ_MODEL,
        api_key=settings.GROQ_API_KEY,
        temperature=temperature,
    )