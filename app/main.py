from pathlib import Path

from fastapi import Depends, FastAPI
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.api.routes import chat as chat_routes
from app.core.config import get_settings

from app.api.routes import chat as chat_routes
from app.api.routes import conversations as conversations_routes


BASE_DIR = Path(__file__).resolve().parent.parent


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=settings.APP_NAME,
        debug=settings.DEBUG,
    )

    app.include_router(chat_routes.router)
    app.include_router(conversations_routes.router)

    @app.get("/api/health", tags=["system"])
    def health():
        return {"status": "ok"}

    @app.get("/api/health/db", tags=["system"])
    def health_db(db: Session = Depends(get_db)):
        db.execute(text("SELECT 1"))
        has_vector = db.execute(
            text("SELECT EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'vector')")
        ).scalar()
        return {"status": "ok", "pgvector": bool(has_vector)}

    public_dir = BASE_DIR / "public"
    if public_dir.exists():
        app.mount(
            "/",
            StaticFiles(directory=public_dir, html=True),
            name="public",
        )

    return app


app = create_app()