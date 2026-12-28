import uuid

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user_id, get_db
from app.llm.graph import delete_checkpoints
from app.schemas.conversation import (
    ConversationDetailOut,
    ConversationOut,
    ConversationUpdate,
)
from app.services import conversation_service

router = APIRouter(prefix="/api/conversations", tags=["conversations"])


@router.get("", response_model=list[ConversationOut])
def list_conversations(
    user_id: uuid.UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    return conversation_service.list_conversations(db, user_id)


@router.get("/{conversation_id}", response_model=ConversationDetailOut)
def get_conversation(
    conversation_id: uuid.UUID,
    user_id: uuid.UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    conv = conversation_service.get_conversation(db, conversation_id, user_id)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation nahi mili")
    return conv


@router.patch("/{conversation_id}", response_model=ConversationOut)
def rename_conversation(
    conversation_id: uuid.UUID,
    payload: ConversationUpdate,
    user_id: uuid.UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    conv = conversation_service.update_conversation_title(
        db, conversation_id, user_id, payload.title
    )
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation nahi mili")
    return conv


@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(
    conversation_id: uuid.UUID,
    user_id: uuid.UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    if not conversation_service.delete_conversation(db, conversation_id, user_id):
        raise HTTPException(status_code=404, detail="Conversation nahi mili")
    delete_checkpoints(conversation_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
