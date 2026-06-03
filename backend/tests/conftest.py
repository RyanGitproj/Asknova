"""Shared test fixtures for the AskNova test suite.

IMPORTANT: The DATABASE_URL environment variable is set to a SQLite URL at the
very top of this file, BEFORE any app imports. This ensures that when
``app.database`` creates its module-level engine, it uses SQLite instead of
PostgreSQL (which may not be available in the test environment).
"""

import csv
import io
import os
import tempfile
import uuid
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

# ---------------------------------------------------------------------------
# MUST be set BEFORE importing any app modules, because app.database creates
# the engine at module-import time using settings.DATABASE_URL.
# ---------------------------------------------------------------------------
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///test.db")
os.environ.setdefault("UPLOAD_DIR", "/tmp/asknova_test_uploads")
os.environ.setdefault("FAISS_INDEX_PATH", "/tmp/asknova_test_faiss")

import pytest
import pytest_asyncio
from sqlalchemy import event as sa_event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.database import Base
from app.models import Conversation, Dataset, Message
from app.services.llm_service import LLMProvider


# ---------------------------------------------------------------------------
# In-memory SQLite async database fixture
# ---------------------------------------------------------------------------


@pytest_asyncio.fixture
async def test_db():
    """Create an in-memory SQLite async session for testing.

    Creates all tables, yields a session, and drops all tables after.
    """
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        echo=False,
    )

    # SQLite needs foreign-key support enabled per-connection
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

    async with TestSessionLocal() as session:
        yield session

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()


# ---------------------------------------------------------------------------
# Sample data fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def sample_csv_file(tmp_path):
    """Create a temporary CSV file with test data and return its path."""
    csv_path = tmp_path / "test_data.csv"
    rows = [
        {"name": "Alice", "age": 30, "city": "New York", "salary": 85000},
        {"name": "Bob", "age": 25, "city": "Los Angeles", "salary": 72000},
        {"name": "Charlie", "age": 35, "city": "Chicago", "salary": 91000},
        {"name": "Diana", "age": 28, "city": "Houston", "salary": 68000},
        {"name": "Eve", "age": 32, "city": "Phoenix", "salary": 79000},
    ]
    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["name", "age", "city", "salary"])
        writer.writeheader()
        writer.writerows(rows)
    return csv_path


@pytest.fixture
def sample_pdf_bytes():
    """Create minimal valid PDF bytes for testing.

    This is a bare-minimum PDF 1.4 file with one page containing "Hello World".
    """
    pdf_content = b"""%PDF-1.4
1 0 obj
<< /Type /Catalog /Pages 2 0 R >>
endobj
2 0 obj
<< /Type /Pages /Kids [3 0 R] /Count 1 >>
endobj
3 0 obj
<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792]
   /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>
endobj
4 0 obj
<< /Length 44 >>
stream
BT /F1 12 Tf 100 700 Td (Hello World) Tj ET
endstream
endobj
5 0 obj
<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>
endobj
xref
0 6
0000000000 65535 f
0000000009 00000 n
0000000058 00000 n
0000000115 00000 n
0000000266 00000 n
0000000360 00000 n
trailer
<< /Size 6 /Root 1 0 R >>
startxref
441
%%EOF"""
    return pdf_content


# ---------------------------------------------------------------------------
# Mock LLM provider fixture
# ---------------------------------------------------------------------------


class MockLLMProvider(LLMProvider):
    """A mock LLM provider that returns predefined responses.

    You can set the response before calling `ask()` to control what the
    mock returns for each call.
    """

    def __init__(self, responses: list[str] | None = None):
        """Initialize with a list of responses. Each call to `ask()` consumes
        the next response. If the list is exhausted, the last response is
        reused. If no responses are given, a default response is used.
        """
        self._responses = responses or ["This is a mock LLM response."]
        self._call_index = 0
        self.call_history: list[tuple[str, str]] = []  # (prompt, system)

    def ask(self, prompt: str, system: str = "") -> str:
        """Return a predefined response and record the call."""
        self.call_history.append((prompt, system))
        if self._call_index < len(self._responses):
            response = self._responses[self._call_index]
            self._call_index += 1
        else:
            response = self._responses[-1]
        return response

    def stream(self, prompt: str, system: str = ""):
        """Yield the predefined response token by token (word by word)."""
        full_response = self.ask(prompt, system)
        words = full_response.split(" ")
        for i, word in enumerate(words):
            token = word if i == 0 else " " + word
            yield token


@pytest.fixture
def mock_llm_provider():
    """Return a MockLLMProvider instance with default responses."""
    return MockLLMProvider(
        responses=[
            "```sql\nSELECT * FROM data LIMIT 10\n```",  # SQL generation
            "The query returned 10 rows of data.",  # Answer generation
            "Short Title",  # Title generation
        ]
    )


# ---------------------------------------------------------------------------
# Test dataset fixture (depends on test_db)
# ---------------------------------------------------------------------------


@pytest_asyncio.fixture
async def test_dataset(test_db):
    """Create a Dataset record in the test database and return it."""
    dataset_id = uuid.uuid4()
    dataset = Dataset(
        id=dataset_id,
        name="test_data",
        file_type="csv",
        file_path="/tmp/fake_test_data.csv",
        row_count=5,
        page_count=None,
        schema_info='{"columns": [{"name": "name", "type": "TEXT"}, {"name": "age", "type": "INTEGER"}], "row_count": 5}',
    )
    test_db.add(dataset)
    await test_db.flush()
    await test_db.refresh(dataset)
    return dataset
