from dataclasses import dataclass

from app.core.config import get_settings


@dataclass(frozen=True)
class ModelSpec:
    id: str        # "provider:model-name", frontend isi ko bhejta hai
    label: str     # dropdown mein dikhne wala naam
    provider: str  # groq | cohere
    name: str      # provider ka asli model naam


def _all_models() -> list[ModelSpec]:
    return [
        ModelSpec("groq:openai/gpt-oss-120b", "GPT-OSS 120B (Groq)", "groq", "openai/gpt-oss-120b"),
        ModelSpec("groq:openai/gpt-oss-20b", "GPT-OSS 20B (Groq)", "groq", "openai/gpt-oss-20b"),
        ModelSpec("cohere:command-a-03-2025", "Command A (Cohere)", "cohere", "command-a-03-2025"),
        ModelSpec("cohere:c4ai-aya-expanse-32b", "Aya Expanse 32B (Cohere)", "cohere", "c4ai-aya-expanse-32b"),
    ]


def _provider_has_key(provider: str) -> bool:
    s = get_settings()
    return bool({
        "groq": s.GROQ_API_KEY,
        "cohere": s.COHERE_API_KEY,
    }.get(provider))


def available_models() -> list[ModelSpec]:
    return [m for m in _all_models() if _provider_has_key(m.provider)]


def default_model_id() -> str:
    return "groq:openai/gpt-oss-120b"


def resolve_model(model_id: str | None) -> ModelSpec | None:
    """None return hoga agar model unknown ho ya uski key set na ho."""
    target = model_id or default_model_id()
    return next((m for m in available_models() if m.id == target), None)