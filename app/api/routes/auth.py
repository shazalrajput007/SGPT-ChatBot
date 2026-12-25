import logging

from authlib.integrations.base_client.errors import OAuthError
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import RedirectResponse

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.oauth import get_oauth
from app.core.security import clear_auth_cookie, create_access_token, set_auth_cookie
from app.db.session import get_session_factory
from app.models.user import User
from app.schemas.auth import UserOut
from app.services import auth_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _save_user(info: dict) -> User:
    with get_session_factory()() as db:
        return auth_service.upsert_google_user(
            db,
            google_id=info["sub"],
            email=info["email"],
            name=info.get("name"),
            avatar_url=info.get("picture"),
        )


@router.get("/google/login")
async def google_login(request: Request):
    settings = get_settings()
    if not settings.GOOGLE_CLIENT_ID or not settings.GOOGLE_CLIENT_SECRET:
        raise HTTPException(status_code=500, detail="Google OAuth configure nahi hai")

    redirect_uri = f"{settings.base_url}/api/auth/callback"
    return await get_oauth().google.authorize_redirect(request, redirect_uri)


@router.get("/callback")
async def google_callback(request: Request):
    try:
        token = await get_oauth().google.authorize_access_token(request)
    except OAuthError:
        logger.exception("Google OAuth failed")
        return RedirectResponse("/login.html?error=oauth_failed")

    info = token.get("userinfo")
    if not info or not info.get("email") or not info.get("email_verified", False):
        return RedirectResponse("/login.html?error=email_not_verified")

    user = await run_in_threadpool(_save_user, info)

    response = RedirectResponse("/", status_code=302)
    set_auth_cookie(response, create_access_token(user.id))
    return response


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user


@router.post("/logout")
def logout(response: Response):
    clear_auth_cookie(response)
    return {"status": "ok"}