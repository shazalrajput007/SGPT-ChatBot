import uuid

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    conversation_id: uuid.UUID | None = None
    model: str | None = None
    web_search: bool = False


class ChatResponse(BaseModel):
    reply: str
    model: str
    conversation_id: uuid.UUID | None = None