"""Unit tests for DatasetService."""

import json
import uuid
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.exceptions import FileProcessingError, NotFoundError
from app.models import Dataset
from app.services.dataset_service import DatasetService


# ---------------------------------------------------------------------------
# test_upload_csv_file
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_upload_csv_file(test_db, sample_csv_file, tmp_path):
    """upload_file should save a CSV, run ingestion, and return a DatasetResponse."""
    service = DatasetService(test_db)

    # Use a dedicated upload directory separate from the sample_csv_file location
    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir()

    # Build a fake UploadFile
    upload_file = MagicMock()
    upload_file.filename = "test_data.csv"
    with open(sample_csv_file, "rb") as f:
        upload_file.read = AsyncMock(return_value=f.read())

    # Patch settings.UPLOAD_DIR so files land in upload_dir
    with patch("app.services.dataset_service.settings") as mock_settings, \
         patch("app.services.ingestion_service.settings") as ingestion_settings:
        mock_settings.UPLOAD_DIR = str(upload_dir)
        mock_settings.FAISS_INDEX_PATH = str(tmp_path / "faiss")
        ingestion_settings.UPLOAD_DIR = str(upload_dir)
        ingestion_settings.MAX_FILE_SIZE_MB = 50

        result = await service.upload_file(upload_file)

    assert result.name == "test_data"
    assert result.file_type == "csv"
    assert result.row_count == 5
    assert result.id is not None

    # Verify a file was saved in the upload directory
    saved_files = list(upload_dir.glob("*.csv"))
    assert len(saved_files) == 1


# ---------------------------------------------------------------------------
# test_upload_invalid_file_type
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_upload_invalid_file_type(test_db, tmp_path):
    """upload_file should raise FileProcessingError for unsupported file types."""
    service = DatasetService(test_db)

    upload_file = MagicMock()
    upload_file.filename = "malware.exe"
    upload_file.read = AsyncMock(return_value=b"binary garbage")

    with patch("app.services.dataset_service.settings") as mock_settings:
        mock_settings.UPLOAD_DIR = str(tmp_path)
        with pytest.raises(FileProcessingError, match="Unsupported file type"):
            await service.upload_file(upload_file)


# ---------------------------------------------------------------------------
# test_get_dataset
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_get_dataset(test_db, test_dataset):
    """get_dataset should return a DatasetDetail for an existing dataset."""
    service = DatasetService(test_db)

    result = await service.get_dataset(test_dataset.id)

    assert result.id == test_dataset.id
    assert result.name == "test_data"
    assert result.file_type == "csv"
    assert result.row_count == 5
    assert result.conversations == []  # no conversations yet


@pytest.mark.asyncio
async def test_get_dataset_not_found(test_db):
    """get_dataset should raise NotFoundError for a non-existent dataset."""
    service = DatasetService(test_db)

    with pytest.raises(NotFoundError, match="not found"):
        await service.get_dataset(uuid.uuid4())


# ---------------------------------------------------------------------------
# test_list_datasets
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_list_datasets(test_db, test_dataset):
    """list_datasets should return a DatasetList with the created datasets."""
    service = DatasetService(test_db)

    result = await service.list_datasets()

    assert result.total >= 1
    assert any(d.name == "test_data" for d in result.datasets)


@pytest.mark.asyncio
async def test_list_datasets_empty(test_db):
    """list_datasets should return an empty list when no datasets exist."""
    service = DatasetService(test_db)

    result = await service.list_datasets()

    assert result.total == 0
    assert result.datasets == []


# ---------------------------------------------------------------------------
# test_delete_dataset
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_delete_dataset(test_db, test_dataset, tmp_path):
    """delete_dataset should remove the dataset from the database."""
    service = DatasetService(test_db)

    with patch("app.services.dataset_service.settings") as mock_settings:
        mock_settings.FAISS_INDEX_PATH = str(tmp_path)

        deleted = await service.delete_dataset(test_dataset.id)

    assert deleted is True

    # Verify it's actually gone
    with pytest.raises(NotFoundError):
        await service.get_dataset(test_dataset.id)


@pytest.mark.asyncio
async def test_delete_dataset_not_found(test_db):
    """delete_dataset should raise NotFoundError for a non-existent dataset."""
    service = DatasetService(test_db)

    with pytest.raises(NotFoundError, match="not found"):
        await service.delete_dataset(uuid.uuid4())


@pytest.mark.asyncio
async def test_delete_dataset_removes_uploaded_file(test_db, tmp_path):
    """delete_dataset should remove the uploaded file from disk."""
    # Create a dummy file on disk
    csv_path = tmp_path / "deleteme.csv"
    csv_path.write_text("name,age\nAlice,30")

    # Create a dataset that references this file
    dataset_id = uuid.uuid4()
    dataset = Dataset(
        id=dataset_id,
        name="deleteme",
        file_type="csv",
        file_path=str(csv_path),
        row_count=1,
        schema_info=None,
    )
    test_db.add(dataset)
    await test_db.flush()

    service = DatasetService(test_db)

    with patch("app.services.dataset_service.settings") as mock_settings:
        mock_settings.FAISS_INDEX_PATH = str(tmp_path / "faiss")
        await service.delete_dataset(dataset_id)

    # The file should be removed from disk
    assert not csv_path.exists()
