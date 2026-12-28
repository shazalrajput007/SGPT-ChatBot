from langchain_core.language_models.chat_models import BaseChatModel

from app.core.config import get_settings
from app.llm.registry import ModelSpec


def get_chat_model(
    spec: ModelSpec,
    temperature: float = 0.7,
    disable_streaming: str | bool = False,
) -> BaseChatModel:
    s = get_settings()

    # Import andar hai taake kisi package ya key ki kami se poori app crash na ho
    if spec.provider == "groq":
        from langchain_groq import ChatGroq
        return ChatGroq(
            model=spec.name,
            api_key=s.GROQ_API_KEY,
            temperature=temperature,
            disable_streaming=disable_streaming,
        )

    if spec.provider == "cohere":
        from langchain_cohere import ChatCohere
        return ChatCohere(
            model=spec.name,
            cohere_api_key=s.COHERE_API_KEY,
            temperature=temperature,
        )

    raise ValueError(f"Unknown provider: {spec.provider}")


def extract_text(content) -> str:
    """Kuch providers content ko string ki jagah blocks ki list mein dete hain."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict) and block.get("type") == "text":
                parts.append(block.get("text", ""))
        return "".join(parts)
    return ""