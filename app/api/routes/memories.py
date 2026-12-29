import uuid

from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import get_current_user_id
from app.services import memory_service

router = APIRouter(prefix="/api/memories", tags=["memories"])


@router.get("")
def list_memories(user_id: uuid.UUID = Depends(get_current_user_id)):
    return memory_service.list_memories(user_id)


@router.delete("/{memory_id}")
def delete_memory(memory_id: uuid.UUID, user_id: uuid.UUID = Depends(get_current_user_id)):
    if not memory_service.delete_memory(user_id, memory_id):
        raise HTTPException(status_code=404, detail="Memory nahi mili")
    return {"ok": True}


@router.delete("")
def delete_all(user_id: uuid.UUID = Depends(get_current_user_id)):
    memory_service.delete_all_memories(user_id)
    return {"ok": True}