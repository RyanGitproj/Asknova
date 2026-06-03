from uuid import UUID

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Dataset


class DatasetRepository:
    """Async repository for Dataset CRUD operations."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(self, dataset: Dataset) -> Dataset:
        """Persist a new Dataset and return it with generated fields populated."""
        self.db.add(dataset)
        await self.db.flush()
        await self.db.refresh(dataset)
        return dataset

    async def get_by_id(self, dataset_id: UUID) -> Dataset | None:
        """Return a single Dataset by its primary key, or None if not found."""
        result = await self.db.execute(
            select(Dataset).where(Dataset.id == dataset_id)
        )
        return result.scalar_one_or_none()

    async def get_all(self, skip: int = 0, limit: int = 100) -> list[Dataset]:
        """Return a paginated list of Datasets ordered by creation time (newest first)."""
        result = await self.db.execute(
            select(Dataset)
            .order_by(Dataset.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_with_conversations(self, dataset_id: UUID) -> Dataset | None:
        """Return a Dataset with its conversations eagerly loaded via selectinload."""
        result = await self.db.execute(
            select(Dataset)
            .options(selectinload(Dataset.conversations))
            .where(Dataset.id == dataset_id)
        )
        return result.scalar_one_or_none()

    async def delete(self, dataset_id: UUID) -> bool:
        """Delete a Dataset by ID. Returns True if a row was deleted, False otherwise."""
        result = await self.db.execute(
            delete(Dataset).where(Dataset.id == dataset_id)
        )
        await self.db.flush()
        return result.rowcount > 0

    async def count(self) -> int:
        """Return the total number of Dataset rows."""
        result = await self.db.execute(
            select(func.count()).select_from(Dataset)
        )
        return result.scalar_one()

    async def update(self, dataset_id: UUID, **kwargs) -> Dataset | None:
        """Update specified fields on a Dataset and return the updated instance.

        Returns None if the Dataset does not exist.
        """
        # Ensure the row exists before attempting an update
        dataset = await self.get_by_id(dataset_id)
        if dataset is None:
            return None

        await self.db.execute(
            update(Dataset).where(Dataset.id == dataset_id).values(**kwargs)
        )
        await self.db.flush()
        await self.db.refresh(dataset)
        return dataset
