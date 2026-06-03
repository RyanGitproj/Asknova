from uuid import UUID

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Conversation


class ConversationRepository:
    """Async repository for Conversation CRUD operations."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(self, conversation: Conversation) -> Conversation:
        """Persist a new Conversation and return it with generated fields populated."""
        self.db.add(conversation)
        await self.db.flush()
        await self.db.refresh(conversation)
        return conversation

    async def get_by_id(self, conversation_id: UUID) -> Conversation | None:
        """Return a single Conversation by its primary key, or None if not found."""
        result = await self.db.execute(
            select(Conversation).where(Conversation.id == conversation_id)
        )
        return result.scalar_one_or_none()

    async def get_by_dataset(
        self, dataset_id: UUID, skip: int = 0, limit: int = 50
    ) -> list[Conversation]:
        """Return a paginated list of Conversations for a given Dataset, newest first."""
        result = await self.db.execute(
            select(Conversation)
            .where(Conversation.dataset_id == dataset_id)
            .order_by(Conversation.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_with_messages(self, conversation_id: UUID) -> Conversation | None:
        """Return a Conversation with its messages eagerly loaded via selectinload."""
        result = await self.db.execute(
            select(Conversation)
            .options(selectinload(Conversation.messages))
            .where(Conversation.id == conversation_id)
        )
        return result.scalar_one_or_none()

    async def delete(self, conversation_id: UUID) -> bool:
        """Delete a Conversation by ID. Returns True if a row was deleted, False otherwise."""
        result = await self.db.execute(
            delete(Conversation).where(Conversation.id == conversation_id)
        )
        await self.db.flush()
        return result.rowcount > 0

    async def update_title(
        self, conversation_id: UUID, title: str
    ) -> Conversation | None:
        """Update the title of a Conversation and return the updated instance.

        Returns None if the Conversation does not exist.
        """
        conversation = await self.get_by_id(conversation_id)
        if conversation is None:
            return None

        await self.db.execute(
            update(Conversation)
            .where(Conversation.id == conversation_id)
            .values(title=title)
        )
        await self.db.flush()
        await self.db.refresh(conversation)
        return conversation

    async def count_by_dataset(self, dataset_id: UUID) -> int:
        """Return the number of Conversations belonging to a Dataset."""
        result = await self.db.execute(
            select(func.count())
            .select_from(Conversation)
            .where(Conversation.dataset_id == dataset_id)
        )
        return result.scalar_one()
