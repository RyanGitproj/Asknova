"""Integration tests for the /api/datasets endpoints."""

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


# ---------------------------------------------------------------------------
# Fixtures for integration tests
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

    # Patch settings so uploads/FAISS go to tmp_path
    with patch("app.services.dataset_service.settings") as ds_settings, \
         patch("app.services.ingestion_service.settings") as ing_settings:
        ds_settings.UPLOAD_DIR = str(tmp_path / "uploads")
        ds_settings.FAISS_INDEX_PATH = str(tmp_path / "faiss")
        ds_settings.MAX_FILE_SIZE_MB = 50
        ing_settings.UPLOAD_DIR = str(tmp_path / "uploads")
        ing_settings.MAX_FILE_SIZE_MB = 50

        (tmp_path / "uploads").mkdir(parents=True, exist_ok=True)
        (tmp_path / "faiss").mkdir(parents=True, exist_ok=True)

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            yield client, TestSessionLocal

    app.dependency_overrides.clear()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


def _make_csv_bytes() -> bytes:
    """Return bytes of a valid CSV file for upload tests."""
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=["name", "age", "city", "salary"])
    writer.writeheader()
    writer.writerow({"name": "Alice", "age": 30, "city": "New York", "salary": 85000})
    writer.writerow({"name": "Bob", "age": 25, "city": "LA", "salary": 72000})
    return buf.getvalue().encode("utf-8")


# ---------------------------------------------------------------------------
# test_upload_file_endpoint
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_upload_file_endpoint(app_and_client):
    """POST /api/datasets/ should upload a CSV and return 201 with dataset data."""
    client, _ = app_and_client

    csv_bytes = _make_csv_bytes()

    response = await client.post(
        "/api/datasets/",
        files={"file": ("employees.csv", csv_bytes, "text/csv")},
    )

    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "employees"
    assert data["file_type"] == "csv"
    assert data["row_count"] == 2
    assert data["id"] is not None


# ---------------------------------------------------------------------------
# test_list_datasets_endpoint
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_list_datasets_endpoint(app_and_client):
    """GET /api/datasets/ should return a list of datasets."""
    client, _ = app_and_client

    # Upload a dataset first
    csv_bytes = _make_csv_bytes()
    await client.post(
        "/api/datasets/",
        files={"file": ("list_test.csv", csv_bytes, "text/csv")},
    )

    response = await client.get("/api/datasets/")

    assert response.status_code == 200
    data = response.json()
    assert "datasets" in data
    assert "total" in data
    assert data["total"] >= 1


@pytest.mark.asyncio
async def test_list_datasets_empty(app_and_client):
    """GET /api/datasets/ should return empty list when no datasets exist."""
    client, _ = app_and_client

    response = await client.get("/api/datasets/")

    assert response.status_code == 200
    data = response.json()
    assert data["datasets"] == []
    assert data["total"] == 0


# ---------------------------------------------------------------------------
# test_get_dataset_endpoint
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_get_dataset_endpoint(app_and_client):
    """GET /api/datasets/{id} should return dataset details with conversations."""
    client, _ = app_and_client

    # Upload first
    csv_bytes = _make_csv_bytes()
    upload_resp = await client.post(
        "/api/datasets/",
        files={"file": ("detail_test.csv", csv_bytes, "text/csv")},
    )
    dataset_id = upload_resp.json()["id"]

    # Get details
    response = await client.get(f"/api/datasets/{dataset_id}")

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == dataset_id
    assert data["name"] == "detail_test"
    assert "conversations" in data


@pytest.mark.asyncio
async def test_get_dataset_not_found(app_and_client):
    """GET /api/datasets/{id} should return 404 for non-existent dataset."""
    client, _ = app_and_client

    fake_id = str(uuid.uuid4())
    response = await client.get(f"/api/datasets/{fake_id}")

    assert response.status_code == 404


# ---------------------------------------------------------------------------
# test_delete_dataset_endpoint
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_delete_dataset_endpoint(app_and_client):
    """DELETE /api/datasets/{id} should remove the dataset and return 204."""
    client, _ = app_and_client

    # Upload first
    csv_bytes = _make_csv_bytes()
    upload_resp = await client.post(
        "/api/datasets/",
        files={"file": ("delete_test.csv", csv_bytes, "text/csv")},
    )
    dataset_id = upload_resp.json()["id"]

    # Delete
    response = await client.delete(f"/api/datasets/{dataset_id}")
    assert response.status_code == 204

    # Confirm it's gone
    get_resp = await client.get(f"/api/datasets/{dataset_id}")
    assert get_resp.status_code == 404


@pytest.mark.asyncio
async def test_delete_dataset_not_found(app_and_client):
    """DELETE /api/datasets/{id} should return 404 for non-existent dataset."""
    client, _ = app_and_client

    fake_id = str(uuid.uuid4())
    response = await client.delete(f"/api/datasets/{fake_id}")
    assert response.status_code == 404


# ---------------------------------------------------------------------------
# test_upload_exceeds_size_limit
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_upload_exceeds_size_limit(app_and_client, tmp_path):
    """POST /api/datasets/ should reject files exceeding the size limit."""
    client, _ = app_and_client

    # Create a file that triggers the size limit by patching MAX_FILE_SIZE_MB to 0
    with patch("app.services.ingestion_service.settings") as ing_settings:
        ing_settings.UPLOAD_DIR = str(tmp_path / "uploads")
        ing_settings.MAX_FILE_SIZE_MB = 0  # Zero MB = everything is too large

        csv_bytes = _make_csv_bytes()
        response = await client.post(
            "/api/datasets/",
            files={"file": ("big_file.csv", csv_bytes, "text/csv")},
        )

    assert response.status_code == 422
    assert "exceeds" in response.json()["detail"].lower() or "size" in response.json()["detail"].lower()
