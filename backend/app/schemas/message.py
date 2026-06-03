import json
import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, field_validator


class MessageCreate(BaseModel):
    """Schema for creating a new message."""

    conversation_id: uuid.UUID
    role: str  # "user" or "assistant"
    content: str
    metadata_json: Optional[dict] = None


class MessageResponse(BaseModel):
    """Schema returned when reading a message."""

    id: uuid.UUID
    conversation_id: uuid.UUID
    role: str
    content: str
    metadata_json: Optional[dict] = None
    created_at: datetime

    model_config = {"from_attributes": True}

    @field_validator("metadata_json", mode="before")
    @classmethod
    def _deserialize_metadata(cls, v):
        """Deserialize JSON string from the database into a dict.

        The ORM model stores metadata_json as a Text column (JSON string).
        This validator ensures the string is parsed before Pydantic validation.
        """
        if isinstance(v, str):
            try:
                return json.loads(v)
            except (json.JSONDecodeError, TypeError):
                return None
        return v
