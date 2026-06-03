import uuid

from sqlalchemy import Column, DateTime, Integer, String, Text, Uuid, func
from sqlalchemy.orm import relationship

from app.database import Base


class Dataset(Base):
    """Represents an uploaded dataset (CSV, XLSX, or PDF)."""

    __tablename__ = "datasets"

    id = Column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4,
        index=True,
    )
    name = Column(String(255), nullable=False)
    file_type = Column(String(10), nullable=False)  # csv / xlsx / pdf
    file_path = Column(String(500), nullable=False)
    row_count = Column(Integer, nullable=True)
    page_count = Column(Integer, nullable=True)
    schema_info = Column(Text, nullable=True)  # JSON string of column schema
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships
    conversations = relationship(
        "Conversation",
        back_populates="dataset",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    def __repr__(self) -> str:
        return f"<Dataset id={self.id} name={self.name!r} type={self.file_type}>"
