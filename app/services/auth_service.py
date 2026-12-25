from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User


def upsert_google_user(
    db: Session,
    *,
    google_id: str,
    email: str,
    name: str | None,
    avatar_url: str | None,
) -> User:
    user = db.scalar(select(User).where(User.google_id == google_id))
    if not user:
        user = db.scalar(select(User).where(User.email == email))

    if user:
        user.google_id = google_id
        user.name = name or user.name
        user.avatar_url = avatar_url or user.avatar_url
    else:
        user = User(google_id=google_id, email=email, name=name, avatar_url=avatar_url)
        db.add(user)

    db.commit()
    db.refresh(user)
    return user