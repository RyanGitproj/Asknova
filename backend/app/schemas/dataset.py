import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class DatasetCreate(BaseModel):
    """Schema for creating a dataset. Fields are populated by the upload handler."""

    pass


class DatasetResponse(BaseModel):
    """Schema returned when reading a dataset."""

    id: uuid.UUID
    name: str
    file_type: str
    file_path: str
    row_count: Optional[int] = None
    page_count: Optional[int] = None
    schema_info: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class DatasetDetail(DatasetResponse):
    """Extended dataset response including related conversations."""

    conversations: list["ConversationResponse"] = Field(default_factory=list)

    model_config = {"from_attributes": True}


# Forward reference resolved after ConversationResponse is importable
from app.schemas.conversation import ConversationResponse  # noqa: E402

DatasetDetail.model_rebuild()


class DatasetList(BaseModel):
    """Paginated list of datasets."""

    datasets: list[DatasetResponse]
    total: int

    model_config = {"from_attributes": True}
