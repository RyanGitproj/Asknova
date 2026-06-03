"""Query endpoints for the AskNova API."""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.responses import StreamingResponse

from app.config import settings
from app.database import get_db
from app.schemas.query import QueryRequest, QueryResponse
from app.services.llm_service import get_llm_provider
from app.services.query_service import QueryService

router = APIRouter(prefix="/api", tags=["query"])


class FreeChatRequest(BaseModel):
    """Schema for free-form chat without a dataset."""

    question: str = Field(..., min_length=1, max_length=5000)
    llm_provider: Optional[str] = None


class FreeChatResponse(BaseModel):
    """Schema for the free-form chat response."""

    answer: str
    llm_provider: str


@router.post("/datasets/{dataset_id}/ask", response_model=QueryResponse)
async def ask_dataset(
    dataset_id: UUID,
    body: QueryRequest,
    db: AsyncSession = Depends(get_db),
) -> QueryResponse:
    """Ask a question about a specific dataset.

    Routes the question to the SQL pipeline (CSV/XLSX) or the RAG pipeline (PDF),
    persists the exchange as messages, and returns the answer.
    """
    service = QueryService(db)
    return await service.ask(dataset_id, body)


@router.post("/datasets/{dataset_id}/ask/stream")
async def ask_dataset_stream(
    dataset_id: UUID,
    body: QueryRequest,
    db: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    """Ask a question about a specific dataset and stream the answer via SSE.

    Routes the question to the SQL pipeline (CSV/XLSX) or the RAG pipeline (PDF),
    then streams the natural-language answer token-by-token as Server-Sent Events.

    SSE event format:
    - ``data: {"type": "token", "content": "..."}`` — each token as it arrives
    - ``data: {"type": "done", "conversation_id": "...", ...}`` — final event
      with conversation_id and optional sql_query / result_table / source_passages
    """
    service = QueryService(db)
    return StreamingResponse(
        service.ask_stream(dataset_id, body),
        media_type="text/event-stream",
    )


@router.post("/ask/free", response_model=FreeChatResponse)
async def free_chat(
    body: FreeChatRequest,
) -> FreeChatResponse:
    """Ask a free-form question without a dataset context.

    Uses the configured LLM provider directly — no data lookup, no conversation persistence.
    """
    provider = get_llm_provider(body.llm_provider)
    prompt = (
        "You are a helpful AI assistant. Answer the user's question clearly and concisely. "
        "IMPORTANT: You must answer in the SAME LANGUAGE as the user's question.\n\n"
        f"User question: {body.question}"
    )
    answer = provider.ask(prompt=prompt)
    used_provider = body.llm_provider or settings.LLM_PROVIDER
    return FreeChatResponse(
        answer=answer,
        llm_provider=used_provider,
    )
