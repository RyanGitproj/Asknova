"""Unit tests for the SQL service (DuckDB SQL generation and execution)."""

import json
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from app.exceptions import FileProcessingError, LLMError
from app.services import sql_service
from app.services.sql_service import (
    _extract_sql_from_response,
    close_connection,
    extract_schema,
    generate_and_execute,
    get_connection,
)
from tests.conftest import MockLLMProvider


# ---------------------------------------------------------------------------
# Helper: create a temporary CSV file for DuckDB tests
# ---------------------------------------------------------------------------


def _make_csv(tmp_path: Path, filename: str = "data.csv") -> Path:
    """Write a small CSV and return its path."""
    csv_path = tmp_path / filename
    csv_path.write_text(
        "name,age,city,salary\n"
        "Alice,30,New York,85000\n"
        "Bob,25,Los Angeles,72000\n"
        "Charlie,35,Chicago,91000\n"
        "Diana,28,Houston,68000\n"
        "Eve,32,Phoenix,79000\n"
    )
    return csv_path


# ---------------------------------------------------------------------------
# test_extract_schema
# ---------------------------------------------------------------------------


def test_extract_schema(tmp_path):
    """extract_schema should return columns, sample_rows, and row_count."""
    csv_path = _make_csv(tmp_path)
    dataset_id = "schema-test-1"

    try:
        schema = extract_schema(dataset_id, str(csv_path))

        assert "columns" in schema
        assert "sample_rows" in schema
        assert "row_count" in schema
        assert schema["row_count"] == 5
        assert len(schema["columns"]) == 4  # name, age, city, salary
        col_names = [c["name"] for c in schema["columns"]]
        assert "name" in col_names
        assert "age" in col_names
        assert len(schema["sample_rows"]) == 3  # up to 3 sample rows
    finally:
        close_connection(dataset_id)


def test_extract_schema_invalid_file(tmp_path):
    """extract_schema should raise FileProcessingError for unsupported types."""
    txt_path = tmp_path / "data.txt"
    txt_path.write_text("not a csv")
    dataset_id = "schema-test-invalid"

    with pytest.raises(FileProcessingError):
        extract_schema(dataset_id, str(txt_path))


# ---------------------------------------------------------------------------
# test_generate_sql_query
# ---------------------------------------------------------------------------


def test_extract_sql_from_response_with_code_block():
    """_extract_sql_from_response should extract SQL from a ```sql block."""
    response = "Here is the query:\n```sql\nSELECT * FROM data\n```\nDone."
    result = _extract_sql_from_response(response)
    assert result == "SELECT * FROM data"


def test_extract_sql_from_response_without_code_block():
    """_extract_sql_from_response should return the stripped text when no block."""
    response = "SELECT * FROM data"
    result = _extract_sql_from_response(response)
    assert result == "SELECT * FROM data"


def test_extract_sql_from_response_generic_code_block():
    """_extract_sql_from_response should handle generic ``` blocks."""
    response = "```\nSELECT COUNT(*) FROM data\n```"
    result = _extract_sql_from_response(response)
    assert result == "SELECT COUNT(*) FROM data"


def test_extract_sql_from_response_multiple_blocks():
    """_extract_sql_from_response should return the last SQL block found."""
    response = (
        "First:\n```sql\nSELECT 1\n```\n"
        "Second:\n```sql\nSELECT 2\n```"
    )
    result = _extract_sql_from_response(response)
    assert result == "SELECT 2"


# ---------------------------------------------------------------------------
# test_execute_sql (via get_connection)
# ---------------------------------------------------------------------------


def test_get_connection_creates_connection(tmp_path):
    """get_connection should create a DuckDB connection and register a 'data' table."""
    csv_path = _make_csv(tmp_path)
    dataset_id = "conn-test-1"

    try:
        conn = get_connection(dataset_id, str(csv_path))
        assert conn is not None

        # The 'data' table should be queryable
        result = conn.execute("SELECT COUNT(*) FROM data").fetchone()
        assert result[0] == 5
    finally:
        close_connection(dataset_id)


def test_get_connection_reuses_existing(tmp_path):
    """get_connection should return the same connection for the same dataset_id."""
    csv_path = _make_csv(tmp_path)
    dataset_id = "conn-test-reuse"

    try:
        conn1 = get_connection(dataset_id, str(csv_path))
        conn2 = get_connection(dataset_id, str(csv_path))
        assert conn1 is conn2
    finally:
        close_connection(dataset_id)


# ---------------------------------------------------------------------------
# test_generate_and_execute_end_to_end
# ---------------------------------------------------------------------------


def test_generate_and_execute_end_to_end(tmp_path):
    """generate_and_execute should produce an answer, sql_query, and result_table."""
    csv_path = _make_csv(tmp_path)
    dataset_id = "e2e-test-1"

    # Use mock LLM that returns a valid SQL query
    mock_provider = MockLLMProvider(
        responses=[
            "```sql\nSELECT COUNT(*) AS total FROM data\n```",
            "There are 5 records in total.",
        ]
    )

    try:
        result = generate_and_execute(
            dataset_id=dataset_id,
            file_path=str(csv_path),
            question="How many records are there?",
            llm_provider=mock_provider,
        )

        assert "answer" in result
        assert "sql_query" in result
        assert "result_table" in result
        assert result["answer"] == "There are 5 records in total."
        assert "SELECT COUNT" in result["sql_query"]
        assert len(result["result_table"]) == 1
        assert result["result_table"][0]["total"] == 5
    finally:
        close_connection(dataset_id)


def test_generate_and_execute_empty_sql_raises(tmp_path):
    """generate_and_execute should raise LLMError if the LLM returns empty SQL."""
    csv_path = _make_csv(tmp_path)
    dataset_id = "e2e-empty-sql"

    mock_provider = MockLLMProvider(responses=["", ""])

    try:
        with pytest.raises(LLMError, match="empty SQL query"):
            generate_and_execute(
                dataset_id=dataset_id,
                file_path=str(csv_path),
                question="How many?",
                llm_provider=mock_provider,
            )
    finally:
        close_connection(dataset_id)


def test_generate_and_execute_bad_sql_raises(tmp_path):
    """generate_and_execute should raise FileProcessingError for invalid SQL."""
    csv_path = _make_csv(tmp_path)
    dataset_id = "e2e-bad-sql"

    mock_provider = MockLLMProvider(
        responses=[
            "```sql\nSELECT * FROM nonexistent_table\n```",
            "This should not be reached.",
        ]
    )

    try:
        with pytest.raises(FileProcessingError, match="SQL execution failed"):
            generate_and_execute(
                dataset_id=dataset_id,
                file_path=str(csv_path),
                question="Bad query?",
                llm_provider=mock_provider,
            )
    finally:
        close_connection(dataset_id)


# ---------------------------------------------------------------------------
# test_close_connection
# ---------------------------------------------------------------------------


def test_close_connection(tmp_path):
    """close_connection should remove the DuckDB connection from the cache."""
    csv_path = _make_csv(tmp_path)
    dataset_id = "close-test-1"

    conn = get_connection(dataset_id, str(csv_path))
    assert dataset_id in sql_service._duckdb_connections

    close_connection(dataset_id)
    assert dataset_id not in sql_service._duckdb_connections


def test_close_connection_idempotent():
    """close_connection should not raise if the connection doesn't exist."""
    close_connection("nonexistent-dataset-id")  # should not raise


def test_close_all_connections(tmp_path):
    """close_all_connections should remove all cached connections."""
    csv_path = _make_csv(tmp_path)

    get_connection("all-close-1", str(csv_path))
    get_connection("all-close-2", str(csv_path))

    assert len(sql_service._duckdb_connections) >= 2

    sql_service.close_all_connections()

    assert len(sql_service._duckdb_connections) == 0
