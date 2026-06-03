"""Integration tests for the /api query endpoints."""

import csv
import io
import uuid
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event as sa_event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.database import Base, get_db
from app.main import create_app
from app.models import Dataset
from tests.conftest import MockLLMProvider


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest_asyncio.fixture
async def app_and_client(tmp_path):
    """Create a test app with an in-memory SQLite database and an AsyncClient."""
    engine = create_async_engine("sqlite+aiosqlite://", echo=False)

    @sa_event.listens_for(engine.sync_engine, "connect")
    def _set_sqlite_pragma(dbapi_conn, connection_record):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    TestSessionLocal = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    async def _override_get_db():
        async with TestSessionLocal() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise
            finally:
                await session.close()

    app = create_app()
    app.dependency_overrides[get_db] = _override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client, TestSessionLocal, tmp_path

    app.dependency_overrides.clear()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


def _make_csv_bytes() -> bytes:
    """Return bytes of a valid CSV file."""
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=["name", "age", "city", "salary"])
    writer.writeheader()
    writer.writerow({"name": "Alice", "age": 30, "city": "New York", "salary": 85000})
    writer.writerow({"name": "Bob", "age": 25, "city": "LA", "salary": 72000})
    writer.writerow({"name": "Charlie", "age": 35, "city": "Chicago", "salary": 91000})
    return buf.getvalue().encode("utf-8")


async def _upload_csv_dataset(client, tmp_path, filename="query_test.csv"):
    """Helper: upload a CSV and return the dataset ID."""
    csv_bytes = _make_csv_bytes()
    with patch("app.services.dataset_service.settings") as ds_settings, \
         patch("app.services.ingestion_service.settings") as ing_settings:
        ds_settings.UPLOAD_DIR = str(tmp_path / "uploads")
        ds_settings.FAISS_INDEX_PATH = str(tmp_path / "faiss")
        ds_settings.MAX_FILE_SIZE_MB = 50
        ing_settings.UPLOAD_DIR = str(tmp_path / "uploads")
        ing_settings.MAX_FILE_SIZE_MB = 50
        (tmp_path / "uploads").mkdir(parents=True, exist_ok=True)

        resp = await client.post(
            "/api/datasets/",
            files={"file": (filename, csv_bytes, "text/csv")},
        )
    return resp.json()["id"]


# ---------------------------------------------------------------------------
# test_ask_dataset_csv
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_ask_dataset_csv(app_and_client):
    """POST /api/datasets/{id}/ask should process a CSV query and return an answer."""
    client, _, tmp_path = app_and_client

    dataset_id = await _upload_csv_dataset(client, tmp_path)

    # Mock the LLM provider so we don't need a real API key
    mock_provider = MockLLMProvider(
        responses=[
            "```sql\nSELECT COUNT(*) AS total FROM data\n```",
            "There are 3 records in the dataset.",
            "Data Count Query",
        ]
    )

    with patch("app.services.query_service.get_llm_provider", return_value=mock_provider):
        response = await client.post(
            f"/api/datasets/{dataset_id}/ask",
            json={"question": "How many records are there?"},
        )

    assert response.status_code == 200
    data = response.json()
    assert "answer" in data
    assert "conversation_id" in data
    assert "sql_query" in data
    assert "result_table" in data


# ---------------------------------------------------------------------------
# test_ask_free_chat
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_ask_free_chat(app_and_client):
    """POST /api/ask/free should return an answer from the LLM directly."""
    client, _, _ = app_and_client

    mock_provider = MockLLMProvider(responses=["42 is the answer to everything."])

    with patch("app.routers.query.get_llm_provider", return_value=mock_provider):
        response = await client.post(
            "/api/ask/free",
            json={"question": "What is the meaning of life?"},
        )

    assert response.status_code == 200
    data = response.json()
    assert data["answer"] == "42 is the answer to everything."
    assert "llm_provider" in data


# ---------------------------------------------------------------------------
# test_ask_nonexistent_dataset
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_ask_nonexistent_dataset(app_and_client):
    """POST /api/datasets/{id}/ask should return 404 for non-existent dataset."""
    client, _, _ = app_and_client

    fake_id = str(uuid.uuid4())
    response = await client.post(
        f"/api/datasets/{fake_id}/ask",
        json={"question": "What is the data about?"},
    )

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_ask_dataset_with_invalid_question(app_and_client):
    """POST /api/datasets/{id}/ask should reject empty questions."""
    client, _, tmp_path = app_and_client

    dataset_id = await _upload_csv_dataset(client, tmp_path)

    response = await client.post(
        f"/api/datasets/{dataset_id}/ask",
        json={"question": ""},
    )

    assert response.status_code == 422
