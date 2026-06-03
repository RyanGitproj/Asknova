import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class ConversationCreate(BaseModel):
    """Schema for creating a new conversation."""

    dataset_id: uuid.UUID
    title: Optional[str] = "New Conversation"


class ConversationResponse(BaseModel):
    """Schema returned when reading a conversation."""

    id: uuid.UUID
    dataset_id: uuid.UUID
    title: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ConversationDetail(ConversationResponse):
    """Extended conversation response including all messages."""

    messages: list["MessageResponse"] = Field(default_factory=list)

    model_config = {"from_attributes": True}


# Forward reference resolved after MessageResponse is importable
from app.schemas.message import MessageResponse  # noqa: E402

ConversationDetail.model_rebuild()
