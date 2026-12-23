from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.routes import chat as chat_routes
from app.core.config import get_settings

BASE_DIR = Path(__file__).resolve().parent.parent


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=settings.APP_NAME,
        debug=settings.DEBUG,
    )

    # API routes pehle register hon
    app.include_router(chat_routes.router)

    @app.get("/api/health", tags=["system"])
    def health():
        return {"status": "ok"}

    # Frontend static files: ye hamesha sab se AAKHIR mein mount hon
    app.mount(
        "/",
        StaticFiles(directory=BASE_DIR / "public", html=True),
        name="public",
    )

    return app


app = create_app()