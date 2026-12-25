from fastapi import APIRouter

from app.llm.registry import available_models, default_model_id

router = APIRouter(prefix="/api/models", tags=["models"])


@router.get("")
def list_models():
    models = available_models()
    ids = {m.id for m in models}
    default = default_model_id()
    if default not in ids and models:
        default = models[0].id
    return {
        "default": default,
        "models": [{"id": m.id, "label": m.label, "provider": m.provider} for m in models],
    }