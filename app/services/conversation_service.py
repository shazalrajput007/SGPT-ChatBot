import uuid
from datetime import datetime, timezone

from sqlalchemy import desc, select
from sqlalchemy.orm import Session, selectinload

from app.models.conversation import Conversation
from app.models.message import Message


def make_title(first_message: str) -> str:
    """Pehle message se short sidebar title banata hai."""
    clean = " ".join(first_message.strip().split())
    if len(clean) <= 50:
        return clean or "New chat"
    return clean[:47].rstrip() + "..."


def list_conversations(db: Session, limit: int = 50) -> list[Conversation]:
    stmt = (
        select(Conversation)
        .order_by(desc(Conversation.updated_at))
        .limit(limit)
    )
    return list(db.scalars(stmt).all())


def get_conversation(db: Session, conversation_id: uuid.UUID) -> Conversation | None:
    stmt = (
        select(Conversation)
        .options(selectinload(Conversation.messages))
        .where(Conversation.id == conversation_id)
    )
    return db.scalar(stmt)


def create_conversation(db: Session, title: str = "New chat") -> Conversation:
    conv = Conversation(title=title)
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return conv


def update_conversation_title(
    db: Session, conversation_id: uuid.UUID, title: str
) -> Conversation | None:
    conv = db.get(Conversation, conversation_id)
    if not conv:
        return None
    conv.title = title.strip()
    conv.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(conv)
    return conv


def delete_conversation(db: Session, conversation_id: uuid.UUID) -> bool:
    conv = db.get(Conversation, conversation_id)
    if not conv:
        return False
    db.delete(conv)
    db.commit()
    return True


def add_message(
    db: Session,
    conversation_id: uuid.UUID,
    role: str,
    content: str,
    model: str | None = None,
) -> Message:
    msg = Message(
        conversation_id=conversation_id,
        role=role,
        content=content,
        model=model,
    )
    db.add(msg)

    conv = db.get(Conversation, conversation_id)
    if conv:
        conv.updated_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(msg)
    return msg


def get_recent_messages(
    db: Session, conversation_id: uuid.UUID, limit: int = 20
) -> list[Message]:
    stmt = (
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(desc(Message.created_at))
        .limit(limit)
    )
    rows = list(db.scalars(stmt).all())
    rows.reverse()  # purane se naye order mein
    return rows