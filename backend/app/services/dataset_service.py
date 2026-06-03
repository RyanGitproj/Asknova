"""Business logic for dataset management.

Orchestrates file upload, ingestion, and CRUD operations on Dataset records.
"""

import json
import logging
import uuid
from pathlib import Path
from uuid import UUID

from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.exceptions import FileProcessingError, NotFoundError
from app.models import Dataset
from app.repositories.conversation_repo import ConversationRepository
from app.repositories.dataset_repo import DatasetRepository
from app.schemas.dataset import DatasetDetail, DatasetList, DatasetResponse
from app.services import ingestion_service, sql_service

logger = logging.getLogger(__name__)

_ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls", ".pdf"}


class DatasetService:
    """Service layer for dataset-related business logic."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.dataset_repo = DatasetRepository(db)
        self.conversation_repo = ConversationRepository(db)

    async def upload_file(self, file: UploadFile) -> DatasetResponse:
        """Process an uploaded file and create a Dataset record.

        Steps:
        1. Validate the file extension.
        2. Save the file to ``settings.UPLOAD_DIR`` with a UUID prefix.
        3. Run ingestion detection and metadata extraction.
        4. Persist the Dataset model.
        5. For PDF files, run the heavy FAISS indexing step.

        Args:
            file: The FastAPI ``UploadFile`` from the request.

        Returns:
            A ``DatasetResponse`` schema with the new dataset's data.

        Raises:
            FileProcessingError: If the file type is invalid or processing fails.
        """
        original_filename = file.filename or "unknown_file"
        suffix = Path(original_filename).suffix.lower()

        if suffix not in _ALLOWED_EXTENSIONS:
            allowed = ", ".join(sorted(_ALLOWED_EXTENSIONS))
            raise FileProcessingError(
                f"Unsupported file type '{suffix}'. Allowed types: {allowed}"
            )

        # Ensure the upload directory exists
        upload_dir = Path(settings.UPLOAD_DIR)
        upload_dir.mkdir(parents=True, exist_ok=True)

        # Save file with UUID prefix to avoid collisions
        file_id = uuid.uuid4()
        safe_name = f"{file_id}{suffix}"
        saved_path = upload_dir / safe_name

        try:
            content = await file.read()
            with open(saved_path, "wb") as f:
                f.write(content)
            logger.info("File saved: %s (%d bytes)", saved_path, len(content))
        except Exception as exc:
            # Clean up partially written file
            if saved_path.exists():
                saved_path.unlink()
            raise FileProcessingError(f"Failed to save uploaded file: {exc}") from exc

        # Ingestion — detect type and extract metadata
        try:
            prep = ingestion_service.detect_and_prepare(
                str(saved_path), original_filename
            )
        except FileProcessingError:
            # Clean up saved file if ingestion fails
            if saved_path.exists():
                saved_path.unlink()
            raise

        # Create the Dataset record
        dataset = Dataset(
            id=file_id,
            name=prep["name"],
            file_type=prep["file_type"],
            file_path=str(saved_path),
            row_count=prep["row_count"],
            page_count=prep["page_count"],
            schema_info=prep["schema_info"],
        )

        dataset = await self.dataset_repo.create(dataset)

        # For PDFs, run the heavy processing (FAISS indexing)
        if dataset.file_type == "pdf":
            try:
                result = ingestion_service.process_pdf_content(
                    str(dataset.id), dataset.file_path
                )
                # Update page_count if it wasn't set during prepare
                if dataset.page_count is None:
                    await self.dataset_repo.update(
                        dataset.id, page_count=result["page_count"]
                    )
                    dataset.page_count = result["page_count"]
            except FileProcessingError:
                logger.error(
                    "FAISS indexing failed for dataset %s; record kept but search will not work",
                    dataset.id,
                )

        return DatasetResponse.model_validate(dataset)

    async def get_dataset(self, dataset_id: UUID) -> DatasetDetail:
        """Return detailed information about a dataset, including its conversations.

        Args:
            dataset_id: The UUID of the dataset.

        Returns:
            A ``DatasetDetail`` schema.

        Raises:
            NotFoundError: If the dataset does not exist.
        """
        dataset = await self.dataset_repo.get_with_conversations(dataset_id)
        if dataset is None:
            raise NotFoundError(f"Dataset {dataset_id} not found")
        return DatasetDetail.model_validate(dataset)

    async def list_datasets(
        self, skip: int = 0, limit: int = 100
    ) -> DatasetList:
        """Return a paginated list of datasets.

        Args:
            skip: Number of records to skip (offset).
            limit: Maximum number of records to return.

        Returns:
            A ``DatasetList`` schema with the datasets and total count.
        """
        datasets = await self.dataset_repo.get_all(skip=skip, limit=limit)
        total = await self.dataset_repo.count()
        return DatasetList(
            datasets=[DatasetResponse.model_validate(d) for d in datasets],
            total=total,
        )

    async def delete_dataset(self, dataset_id: UUID) -> bool:
        """Delete a dataset and clean up all associated resources.

        This removes:
        - DuckDB connection (if any)
        - FAISS index and metadata files (if any)
        - The uploaded file from disk
        - The database record

        Args:
            dataset_id: The UUID of the dataset.

        Returns:
            ``True`` if the record was deleted, ``False`` if it didn't exist.

        Raises:
            NotFoundError: If the dataset does not exist.
        """
        dataset = await self.dataset_repo.get_by_id(dataset_id)
        if dataset is None:
            raise NotFoundError(f"Dataset {dataset_id} not found")

        dataset_id_str = str(dataset_id)

        # Close DuckDB connection if it exists
        sql_service.close_connection(dataset_id_str)

        # Delete FAISS index and metadata files if they exist
        faiss_dir = Path(settings.FAISS_INDEX_PATH)
        index_file = faiss_dir / f"{dataset_id_str}.faiss"
        meta_file = faiss_dir / f"{dataset_id_str}_meta.json"

        for path in (index_file, meta_file):
            if path.exists():
                try:
                    path.unlink()
                    logger.info("Deleted FAISS file: %s", path)
                except OSError as exc:
                    logger.warning("Failed to delete %s: %s", path, exc)

        # Delete the uploaded file from disk
        file_path = Path(dataset.file_path)
        if file_path.exists():
            try:
                file_path.unlink()
                logger.info("Deleted uploaded file: %s", file_path)
            except OSError as exc:
                logger.warning("Failed to delete file %s: %s", file_path, exc)

        # Delete the database record (cascades to conversations and messages)
        return await self.dataset_repo.delete(dataset_id)

    async def get_schema(self, dataset_id: UUID) -> dict:
        """Return the schema information for a dataset.

        For CSV/XLSX files, this uses DuckDB to extract the live schema.
        For PDF files, returns the stored schema_info if available.

        Args:
            dataset_id: The UUID of the dataset.

        Returns:
            A dict with schema details.

        Raises:
            NotFoundError: If the dataset does not exist.
        """
        dataset = await self.dataset_repo.get_by_id(dataset_id)
        if dataset is None:
            raise NotFoundError(f"Dataset {dataset_id} not found")

        if dataset.file_type in ("csv", "xlsx"):
            schema = sql_service.extract_schema(
                str(dataset_id), dataset.file_path
            )
            return schema

        # For PDFs, return stored schema_info if available
        if dataset.schema_info:
            try:
                return json.loads(dataset.schema_info)
            except json.JSONDecodeError:
                return {"raw_schema_info": dataset.schema_info}

        return {"message": "No schema available for PDF datasets"}
