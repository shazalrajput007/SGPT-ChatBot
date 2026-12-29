from pathlib import Path

from fastapi import Depends, FastAPI
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.orm import Session
from starlette.middleware.sessions import SessionMiddleware

from app.api.deps import get_db
from app.api.routes import auth as auth_routes
from app.api.routes import chat as chat_routes
from app.api.routes import conversations as conversations_routes
from app.api.routes import models as models_routes
from app.api.routes import memories as memories_routes
from app.core.config import get_settings

BASE_DIR = Path(__file__).resolve().parent.parent


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(title=settings.APP_NAME, debug=settings.DEBUG)

    # Sirf OAuth ke state/nonce ke liye (login ke dauran). Asli login JWT cookie se hota hai.
    app.add_middleware(
        SessionMiddleware,
        secret_key=settings.SECRET_KEY,
        max_age=3600,
        same_site="lax",
        https_only=settings.cookie_secure,
    )

    @app.middleware("http")
    async def no_cache_api(request, call_next):
        response = await call_next(request)
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    app.include_router(auth_routes.router)
    app.include_router(chat_routes.router)
    app.include_router(conversations_routes.router)
    app.include_router(models_routes.router)
    app.include_router(memories_routes.router)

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
        app.mount("/", StaticFiles(directory=public_dir, html=True), name="public")

    return app


app = create_app()