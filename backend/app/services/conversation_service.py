"""Business logic for conversation management.

Provides CRUD operations for conversations and their messages.
"""

import json
import logging
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import NotFoundError
from app.models import Conversation, Message
from app.repositories.conversation_repo import ConversationRepository
from app.repositories.dataset_repo import DatasetRepository
from app.repositories.message_repo import MessageRepository
from app.schemas.conversation import ConversationDetail, ConversationResponse
from app.schemas.message import MessageResponse

logger = logging.getLogger(__name__)


class ConversationService:
    """Service layer for conversation-related business logic."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.conversation_repo = ConversationRepository(db)
        self.dataset_repo = DatasetRepository(db)
        self.message_repo = MessageRepository(db)

    async def create_conversation(
        self, dataset_id: UUID, title: str | None = None
    ) -> ConversationResponse:
        """Create a new conversation for a dataset.

        Args:
            dataset_id: The UUID of the dataset this conversation belongs to.
            title: Optional title; defaults to "New Conversation".

        Returns:
            A ``ConversationResponse`` schema.

        Raises:
            NotFoundError: If the dataset does not exist.
        """
        # Verify that the dataset exists
        dataset = await self.dataset_repo.get_by_id(dataset_id)
        if dataset is None:
            raise NotFoundError(f"Dataset {dataset_id} not found")

        conversation = Conversation(
            dataset_id=dataset_id,
            title=title or "New Conversation",
        )
        conversation = await self.conversation_repo.create(conversation)
        return ConversationResponse.model_validate(conversation)

    async def get_conversation(self, conversation_id: UUID) -> ConversationDetail:
        """Return a conversation with all its messages.

        Args:
            conversation_id: The UUID of the conversation.

        Returns:
            A ``ConversationDetail`` schema.

        Raises:
            NotFoundError: If the conversation does not exist.
        """
        conversation = await self.conversation_repo.get_with_messages(
            conversation_id
        )
        if conversation is None:
            raise NotFoundError(f"Conversation {conversation_id} not found")
        return ConversationDetail.model_validate(conversation)

    async def list_conversations(
        self, dataset_id: UUID
    ) -> list[ConversationResponse]:
        """Return all conversations for a dataset.

        Args:
            dataset_id: The UUID of the dataset.

        Returns:
            A list of ``ConversationResponse`` schemas.

        Raises:
            NotFoundError: If the dataset does not exist.
        """
        # Verify that the dataset exists
        dataset = await self.dataset_repo.get_by_id(dataset_id)
        if dataset is None:
            raise NotFoundError(f"Dataset {dataset_id} not found")

        conversations = await self.conversation_repo.get_by_dataset(dataset_id)
        return [
            ConversationResponse.model_validate(c) for c in conversations
        ]

    async def get_messages(
        self, conversation_id: UUID
    ) -> list[MessageResponse]:
        """Return all messages for a conversation in chronological order.

        Args:
            conversation_id: The UUID of the conversation.

        Returns:
            A list of ``MessageResponse`` schemas.

        Raises:
            NotFoundError: If the conversation does not exist.
        """
        conversation = await self.conversation_repo.get_by_id(conversation_id)
        if conversation is None:
            raise NotFoundError(f"Conversation {conversation_id} not found")

        messages = await self.message_repo.get_by_conversation(conversation_id)
        return [MessageResponse.model_validate(m) for m in messages]

    async def delete_conversation(self, conversation_id: UUID) -> bool:
        """Delete a conversation and all its messages.

        Args:
            conversation_id: The UUID of the conversation.

        Returns:
            ``True`` if the conversation was deleted, ``False`` otherwise.

        Raises:
            NotFoundError: If the conversation does not exist.
        """
        conversation = await self.conversation_repo.get_by_id(conversation_id)
        if conversation is None:
            raise NotFoundError(f"Conversation {conversation_id} not found")

        return await self.conversation_repo.delete(conversation_id)

    async def add_message(
        self,
        conversation_id: UUID,
        role: str,
        content: str,
        metadata_json: dict | None = None,
    ) -> MessageResponse:
        """Add a message to a conversation.

        Args:
            conversation_id: The UUID of the conversation.
            role: The role of the message author — "user" or "assistant".
            content: The message text.
            metadata_json: Optional dict that will be serialized to JSON
                and stored in the ``metadata_json`` column.

        Returns:
            A ``MessageResponse`` schema.

        Raises:
            NotFoundError: If the conversation does not exist.
        """
        conversation = await self.conversation_repo.get_by_id(conversation_id)
        if conversation is None:
            raise NotFoundError(f"Conversation {conversation_id} not found")

        message = Message(
            conversation_id=conversation_id,
            role=role,
            content=content,
            metadata_json=json.dumps(metadata_json) if metadata_json else None,
        )
        message = await self.message_repo.create(message)
        return MessageResponse.model_validate(message)
