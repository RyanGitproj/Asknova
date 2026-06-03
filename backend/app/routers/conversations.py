"""Conversation and message endpoints for the AskNova API."""

from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.conversation import ConversationResponse
from app.schemas.message import MessageResponse
from app.services.conversation_service import ConversationService

router = APIRouter(prefix="/api", tags=["conversations"])


@router.get("/datasets/{dataset_id}/conversations", response_model=list[ConversationResponse])
async def list_conversations(
    dataset_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> list[ConversationResponse]:
    """Return all conversations for a given dataset."""
    service = ConversationService(db)
    return await service.list_conversations(dataset_id)


@router.get("/conversations/{conversation_id}/messages", response_model=list[MessageResponse])
async def get_messages(
    conversation_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> list[MessageResponse]:
    """Return all messages for a conversation in chronological order."""
    service = ConversationService(db)
    return await service.get_messages(conversation_id)


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(
    conversation_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> None:
    """Delete a conversation and all its messages."""
    service = ConversationService(db)
    await service.delete_conversation(conversation_id)
