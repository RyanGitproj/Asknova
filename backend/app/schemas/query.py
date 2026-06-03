import uuid
from typing import Optional

from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    """Schema for a user query against a dataset."""

    question: str = Field(..., min_length=1, max_length=5000)
    conversation_id: Optional[uuid.UUID] = None
    llm_provider: Optional[str] = None  # overrides the default provider


class SourcePassage(BaseModel):
    """A single source passage retrieved from RAG search."""

    text: str
    page: int
    score: float


class QueryResponse(BaseModel):
    """Schema for the answer returned after processing a query."""

    answer: str
    sql_query: Optional[str] = None
    result_table: Optional[list[dict]] = None
    source_passages: Optional[list[SourcePassage]] = None
    conversation_id: uuid.UUID
