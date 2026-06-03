"""Query routing service — dispatches questions to SQL or RAG pipelines.

Depending on the dataset's file type, this service routes the user's
question to either the DuckDB SQL pipeline (for CSV/XLSX) or the
FAISS-based RAG pipeline (for PDF), then persists the exchange as
messages in a conversation.
"""

import json
import logging
from typing import AsyncGenerator
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import NotFoundError
from app.models import Conversation, Message
from app.repositories.conversation_repo import ConversationRepository
from app.repositories.dataset_repo import DatasetRepository
from app.repositories.message_repo import MessageRepository
from app.schemas.query import QueryRequest, QueryResponse
from app.services import rag_service, sql_service
from app.services.llm_service import get_llm_provider, LLMProvider

logger = logging.getLogger(__name__)


class QueryService:
    """Service layer for processing user queries against datasets."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.dataset_repo = DatasetRepository(db)
        self.conversation_repo = ConversationRepository(db)
        self.message_repo = MessageRepository(db)

    async def ask(
        self, dataset_id: UUID, request: QueryRequest
    ) -> QueryResponse:
        """Process a user question and return an answer.

        The method:
        1. Retrieves the dataset (or raises NotFoundError).
        2. Gets or creates a conversation.
        3. Persists the user message.
        4. Routes to the SQL or RAG pipeline based on file type.
        5. Persists the assistant message with metadata.
        6. Auto-generates a conversation title if this is the first message.

        Args:
            dataset_id: The UUID of the dataset to query.
            request: The ``QueryRequest`` containing the question and options.

        Returns:
            A ``QueryResponse`` with the answer, conversation ID, and optional
            SQL result or source passages.

        Raises:
            NotFoundError: If the dataset or conversation does not exist.
        """
        # Step 1 — retrieve the dataset
        dataset = await self.dataset_repo.get_by_id(dataset_id)
        if dataset is None:
            raise NotFoundError(f"Dataset {dataset_id} not found")

        # Step 2 — get or create conversation
        if request.conversation_id is not None:
            conversation = await self.conversation_repo.get_by_id(
                request.conversation_id
            )
            if conversation is None:
                raise NotFoundError(
                    f"Conversation {request.conversation_id} not found"
                )
            if conversation.dataset_id != dataset_id:
                raise NotFoundError(
                    f"Conversation {request.conversation_id} does not belong "
                    f"to dataset {dataset_id}"
                )
        else:
            conversation = Conversation(
                dataset_id=dataset_id,
                title="New Conversation",
            )
            conversation = await self.conversation_repo.create(conversation)

        conversation_id = conversation.id

        # Step 3 — persist the user message
        user_message = Message(
            conversation_id=conversation_id,
            role="user",
            content=request.question,
            metadata_json=None,
        )
        await self.message_repo.create(user_message)

        # Step 4 — select the LLM provider and route to the correct pipeline
        llm_provider = get_llm_provider(request.llm_provider)

        answer: str = ""
        sql_query: str | None = None
        result_table: list[dict] | None = None
        source_passages: list[dict] | None = None
        assistant_metadata: dict = {}

        if dataset.file_type in ("csv", "xlsx"):
            result = sql_service.generate_and_execute(
                dataset_id=str(dataset_id),
                file_path=dataset.file_path,
                question=request.question,
                llm_provider=llm_provider,
            )
            answer = result["answer"]
            sql_query = result["sql_query"]
            result_table = result["result_table"]
            assistant_metadata = {
                "sql_query": sql_query,
                "result_row_count": len(result_table),
                "result_table": result_table,
            }

        elif dataset.file_type == "pdf":
            result = rag_service.query_pdf(
                dataset_id=str(dataset_id),
                question=request.question,
                llm_provider=llm_provider,
            )
            answer = result["answer"]
            source_passages = result["source_passages"]
            assistant_metadata = {
                "source_count": len(source_passages),
                "source_pages": list(
                    {p["page"] for p in source_passages if "page" in p}
                ),
                "source_passages": source_passages,
            }

        else:
            answer = (
                f"Unsupported file type '{dataset.file_type}'. "
                "Only CSV, XLSX, and PDF files are supported for querying."
            )

        # Step 5 — persist the assistant message with metadata
        assistant_message = Message(
            conversation_id=conversation_id,
            role="assistant",
            content=answer,
            metadata_json=json.dumps(assistant_metadata, default=str),
        )
        await self.message_repo.create(assistant_message)

        # Step 6 — auto-generate conversation title from the first question
        if conversation.title == "New Conversation":
            try:
                generated_title = await self._generate_title(
                    request.question, llm_provider
                )
                await self.conversation_repo.update_title(
                    conversation_id, generated_title
                )
            except Exception as exc:
                logger.warning(
                    "Failed to auto-generate title for conversation %s: %s",
                    conversation_id,
                    exc,
                )

        return QueryResponse(
            answer=answer,
            sql_query=sql_query,
            result_table=result_table,
            source_passages=source_passages,
            conversation_id=conversation_id,
        )

    async def ask_stream(
        self, dataset_id: UUID, request: QueryRequest
    ) -> AsyncGenerator[str, None]:
        """Process a user question and stream the answer back as SSE events.

        The method:
        1. Retrieves the dataset (or raises NotFoundError).
        2. Gets or creates a conversation.
        3. Persists the user message.
        4. Routes to the SQL or RAG pipeline based on file type — the
           retrieval / SQL generation happens synchronously, then the
           natural-language answer is streamed token-by-token.
        5. Persists the full assistant message with metadata once complete.
        6. Auto-generates a conversation title if this is the first message.

        Yields:
            SSE-formatted strings:
            - ``data: {"type": "token", "content": "..."}`` for each token
            - ``data: {"type": "done", "conversation_id": "...", ...}`` at the end

        Raises:
            NotFoundError: If the dataset or conversation does not exist.
        """
        # Step 1 — retrieve the dataset
        dataset = await self.dataset_repo.get_by_id(dataset_id)
        if dataset is None:
            raise NotFoundError(f"Dataset {dataset_id} not found")

        # Step 2 — get or create conversation
        if request.conversation_id is not None:
            conversation = await self.conversation_repo.get_by_id(
                request.conversation_id
            )
            if conversation is None:
                raise NotFoundError(
                    f"Conversation {request.conversation_id} not found"
                )
            if conversation.dataset_id != dataset_id:
                raise NotFoundError(
                    f"Conversation {request.conversation_id} does not belong "
                    f"to dataset {dataset_id}"
                )
        else:
            conversation = Conversation(
                dataset_id=dataset_id,
                title="New Conversation",
            )
            conversation = await self.conversation_repo.create(conversation)

        conversation_id = conversation.id

        # Step 3 — persist the user message
        user_message = Message(
            conversation_id=conversation_id,
            role="user",
            content=request.question,
            metadata_json=None,
        )
        await self.message_repo.create(user_message)

        # Step 4 — select the LLM provider and prepare the stream
        llm_provider = get_llm_provider(request.llm_provider)

        answer_parts: list[str] = []
        sql_query: str | None = None
        result_table: list[dict] | None = None
        source_passages: list[dict] | None = None
        assistant_metadata: dict = {}

        try:
            if dataset.file_type in ("csv", "xlsx"):
                # SQL pipeline — generate & execute synchronously, then stream answer
                result = sql_service.generate_and_execute_stream(
                    dataset_id=str(dataset_id),
                    file_path=dataset.file_path,
                    question=request.question,
                    llm_provider=llm_provider,
                )
                sql_query = result["sql_query"]
                result_table = result["result_table"]
                answer_prompt = result["answer_prompt"]
                assistant_metadata = {
                    "sql_query": sql_query,
                    "result_row_count": len(result_table),
                    "result_table": result_table,
                }

                # Stream tokens from the LLM
                for token in llm_provider.stream(prompt=answer_prompt):
                    answer_parts.append(token)
                    yield f"data: {json.dumps({'type': 'token', 'content': token})}\n\n"

            elif dataset.file_type == "pdf":
                # RAG pipeline — retrieve passages synchronously, then stream answer
                result = rag_service.retrieve_passages(
                    dataset_id=str(dataset_id),
                    question=request.question,
                )
                source_passages = result["source_passages"]
                answer_prompt = result["answer_prompt"]
                assistant_metadata = {
                    "source_count": len(source_passages),
                    "source_pages": list(
                        {p["page"] for p in source_passages if "page" in p}
                    ),
                    "source_passages": source_passages,
                }

                if answer_prompt is None:
                    # No relevant passages found
                    fallback_answer = (
                        "I could not find any relevant passages in the document "
                        "to answer your question."
                    )
                    answer_parts.append(fallback_answer)
                    yield f"data: {json.dumps({'type': 'token', 'content': fallback_answer})}\n\n"
                else:
                    # Stream tokens from the LLM
                    for token in llm_provider.stream(prompt=answer_prompt):
                        answer_parts.append(token)
                        yield f"data: {json.dumps({'type': 'token', 'content': token})}\n\n"

            else:
                unsupported_msg = (
                    f"Unsupported file type '{dataset.file_type}'. "
                    "Only CSV, XLSX, and PDF files are supported for querying."
                )
                answer_parts.append(unsupported_msg)
                yield f"data: {json.dumps({'type': 'token', 'content': unsupported_msg})}\n\n"
        except Exception as exc:
            logger.error("Error during streaming response: %s", exc)
            yield f"data: {json.dumps({'type': 'error', 'message': str(exc)})}\n\n"
            return

        # Step 5 — persist the assistant message with metadata
        full_answer = "".join(answer_parts)
        assistant_message = Message(
            conversation_id=conversation_id,
            role="assistant",
            content=full_answer,
            metadata_json=json.dumps(assistant_metadata, default=str),
        )
        await self.message_repo.create(assistant_message)

        # Step 6 — auto-generate conversation title from the first question
        if conversation.title == "New Conversation":
            try:
                generated_title = await self._generate_title(
                    request.question, llm_provider
                )
                await self.conversation_repo.update_title(
                    conversation_id, generated_title
                )
            except Exception as exc:
                logger.warning(
                    "Failed to auto-generate title for conversation %s: %s",
                    conversation_id,
                    exc,
                )

        # Step 7 — yield the done event
        done_payload: dict = {
            "type": "done",
            "answer": full_answer,
            "conversation_id": str(conversation_id),
        }
        if sql_query is not None:
            done_payload["sql_query"] = sql_query
        if result_table is not None:
            done_payload["result_table"] = result_table
        if source_passages is not None:
            done_payload["source_passages"] = source_passages

        yield f"data: {json.dumps(done_payload, default=str)}\n\n"

    @staticmethod
    async def _generate_title(
        question: str, llm_provider: LLMProvider
    ) -> str:
        """Generate a short conversation title from the first question.

        Falls back to a truncated version of the question if the LLM call
        fails.
        """
        prompt = (
            "Generate a very short title (5-7 words maximum) for a conversation "
            "that starts with the following question. Return ONLY the title, "
            "no quotes, no punctuation at the end:\n\n"
            f"Question: {question}"
        )
        try:
            title = llm_provider.ask(prompt=prompt)
            # Clean up the title — remove quotes, extra whitespace
            title = title.strip().strip('"').strip("'").strip()
            # Enforce maximum length
            if len(title) > 80:
                title = title[:77] + "..."
            return title
        except Exception:
            # Fallback: use the first part of the question
            fallback = question.strip()
            if len(fallback) > 50:
                fallback = fallback[:47] + "..."
            return fallback
