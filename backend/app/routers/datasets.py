"""Dataset CRUD endpoints for the AskNova API."""

from uuid import UUID

from fastapi import APIRouter, Depends, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.dataset import DatasetDetail, DatasetList, DatasetResponse
from app.services.dataset_service import DatasetService

router = APIRouter(prefix="/api/datasets", tags=["datasets"])


@router.post("/", response_model=DatasetResponse, status_code=status.HTTP_201_CREATED)
async def upload_dataset(
    file: UploadFile,
    db: AsyncSession = Depends(get_db),
) -> DatasetResponse:
    """Upload a new dataset file (CSV, XLSX, or PDF).

    The file is saved to disk, ingested, and a Dataset record is created.
    For PDF files, FAISS indexing is performed automatically.
    """
    service = DatasetService(db)
    return await service.upload_file(file)


@router.get("/", response_model=DatasetList)
async def list_datasets(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
) -> DatasetList:
    """Return a paginated list of all datasets."""
    service = DatasetService(db)
    return await service.list_datasets(skip=skip, limit=limit)


@router.get("/{dataset_id}", response_model=DatasetDetail)
async def get_dataset(
    dataset_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> DatasetDetail:
    """Return detailed information about a dataset, including its conversations."""
    service = DatasetService(db)
    return await service.get_dataset(dataset_id)


@router.get("/{dataset_id}/schema")
async def get_dataset_schema(
    dataset_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Return the schema information for a dataset.

    For CSV/XLSX datasets, extracts the live schema via DuckDB.
    For PDF datasets, returns stored schema_info if available.
    """
    service = DatasetService(db)
    return await service.get_schema(dataset_id)


@router.delete("/{dataset_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_dataset(
    dataset_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> None:
    """Delete a dataset and all associated resources (conversations, messages, files, indexes)."""
    service = DatasetService(db)
    await service.delete_dataset(dataset_id)
