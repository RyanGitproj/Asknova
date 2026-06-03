"""Unit tests for the ConversationService."""

import json
import uuid

import pytest

from app.exceptions import NotFoundError
from app.models import Conversation, Dataset
from app.services.conversation_service import ConversationService


# ---------------------------------------------------------------------------
# test_create_conversation
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_create_conversation(test_db, test_dataset):
    """create_conversation should create and return a new ConversationResponse."""
    service = ConversationService(test_db)

    result = await service.create_conversation(
        dataset_id=test_dataset.id,
        title="Test Conversation",
    )

    assert result.dataset_id == test_dataset.id
    assert result.title == "Test Conversation"
    assert result.id is not None


@pytest.mark.asyncio
async def test_create_conversation_default_title(test_db, test_dataset):
    """create_conversation should default title to 'New Conversation' when not provided."""
    service = ConversationService(test_db)

    result = await service.create_conversation(dataset_id=test_dataset.id)

    assert result.title == "New Conversation"


@pytest.mark.asyncio
async def test_create_conversation_dataset_not_found(test_db):
    """create_conversation should raise NotFoundError when dataset does not exist."""
    service = ConversationService(test_db)

    with pytest.raises(NotFoundError, match="Dataset"):
        await service.create_conversation(dataset_id=uuid.uuid4())


# ---------------------------------------------------------------------------
# test_get_conversation
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_get_conversation(test_db, test_dataset):
    """get_conversation should return a ConversationDetail with messages."""
    service = ConversationService(test_db)

    # Create a conversation first
    conv = await service.create_conversation(
        dataset_id=test_dataset.id, title="Fetch Me"
    )

    # Fetch it
    result = await service.get_conversation(conv.id)

    assert result.id == conv.id
    assert result.title == "Fetch Me"
    assert result.dataset_id == test_dataset.id


@pytest.mark.asyncio
async def test_get_conversation_not_found(test_db):
    """get_conversation should raise NotFoundError for a non-existent conversation."""
    service = ConversationService(test_db)

    with pytest.raises(NotFoundError, match="not found"):
        await service.get_conversation(uuid.uuid4())


# ---------------------------------------------------------------------------
# test_add_message
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_add_message(test_db, test_dataset):
    """add_message should persist and return a MessageResponse."""
    service = ConversationService(test_db)

    conv = await service.create_conversation(
        dataset_id=test_dataset.id, title="Msg Test"
    )

    # Add a user message
    user_msg = await service.add_message(
        conversation_id=conv.id,
        role="user",
        content="What is the average salary?",
    )

    assert user_msg.conversation_id == conv.id
    assert user_msg.role == "user"
    assert user_msg.content == "What is the average salary?"
    assert user_msg.id is not None


@pytest.mark.asyncio
async def test_add_message_with_metadata(test_db, test_dataset):
    """add_message should serialize metadata_json dict to a JSON string."""
    service = ConversationService(test_db)

    conv = await service.create_conversation(
        dataset_id=test_dataset.id, title="Meta Test"
    )

    metadata = {"sql_query": "SELECT AVG(salary) FROM data", "row_count": 1}
    assistant_msg = await service.add_message(
        conversation_id=conv.id,
        role="assistant",
        content="The average salary is $79,000.",
        metadata_json=metadata,
    )

    assert assistant_msg.role == "assistant"
    assert assistant_msg.metadata_json is not None
    assert assistant_msg.metadata_json["sql_query"] == "SELECT AVG(salary) FROM data"
    assert assistant_msg.metadata_json["row_count"] == 1


@pytest.mark.asyncio
async def test_add_message_conversation_not_found(test_db):
    """add_message should raise NotFoundError for a non-existent conversation."""
    service = ConversationService(test_db)

    with pytest.raises(NotFoundError, match="not found"):
        await service.add_message(
            conversation_id=uuid.uuid4(),
            role="user",
            content="Hello?",
        )


# ---------------------------------------------------------------------------
# test_delete_conversation
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_delete_conversation(test_db, test_dataset):
    """delete_conversation should remove the conversation from the database."""
    service = ConversationService(test_db)

    conv = await service.create_conversation(
        dataset_id=test_dataset.id, title="Delete Me"
    )

    deleted = await service.delete_conversation(conv.id)
    assert deleted is True

    # Verify it's gone
    with pytest.raises(NotFoundError):
        await service.get_conversation(conv.id)


@pytest.mark.asyncio
async def test_delete_conversation_not_found(test_db):
    """delete_conversation should raise NotFoundError for a non-existent conversation."""
    service = ConversationService(test_db)

    with pytest.raises(NotFoundError, match="not found"):
        await service.delete_conversation(uuid.uuid4())


@pytest.mark.asyncio
async def test_delete_conversation_cascades_messages(test_db, test_dataset):
    """Deleting a conversation should also remove all its messages."""
    service = ConversationService(test_db)

    conv = await service.create_conversation(
        dataset_id=test_dataset.id, title="Cascade Test"
    )

    # Add messages
    await service.add_message(conv.id, "user", "Question 1")
    await service.add_message(conv.id, "assistant", "Answer 1")

    # Verify messages exist
    messages = await service.get_messages(conv.id)
    assert len(messages) == 2

    # Delete conversation
    await service.delete_conversation(conv.id)

    # Messages should be gone too (cascade)
    with pytest.raises(NotFoundError):
        await service.get_messages(conv.id)


# ---------------------------------------------------------------------------
# test_list_conversations
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_list_conversations(test_db, test_dataset):
    """list_conversations should return conversations for a given dataset."""
    service = ConversationService(test_db)

    await service.create_conversation(test_dataset.id, "Conv 1")
    await service.create_conversation(test_dataset.id, "Conv 2")

    result = await service.list_conversations(test_dataset.id)

    assert len(result) == 2
    titles = [c.title for c in result]
    assert "Conv 1" in titles
    assert "Conv 2" in titles


@pytest.mark.asyncio
async def test_list_conversations_dataset_not_found(test_db):
    """list_conversations should raise NotFoundError for a non-existent dataset."""
    service = ConversationService(test_db)

    with pytest.raises(NotFoundError, match="Dataset"):
        await service.list_conversations(uuid.uuid4())
