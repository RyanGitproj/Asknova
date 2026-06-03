"""DuckDB SQL generation and execution service for CSV/Excel files.

Provides utilities to load tabular data into in-memory DuckDB tables,
extract schema information, and use an LLM to generate SQL from natural
language questions, then execute that SQL and produce a natural-language
answer.
"""

import json
import logging
import re
import threading
from pathlib import Path

import duckdb
import pandas as pd

from app.exceptions import FileProcessingError, LLMError
from app.services.llm_service import LLMProvider

logger = logging.getLogger(__name__)

# Module-level connection cache — maps dataset_id to a DuckDB connection.
_duckdb_connections: dict[str, duckdb.DuckDBPyConnection] = {}
_connections_lock = threading.Lock()


def get_connection(dataset_id: str, file_path: str) -> duckdb.DuckDBPyConnection:
    """Get or create a DuckDB connection for a dataset.

    If a connection for *dataset_id* already exists it is returned directly.
    Otherwise a new connection is created, the file is read with pandas,
    and the resulting DataFrame is registered as a DuckDB table called
    ``data``.

    Args:
        dataset_id: Unique identifier for the dataset (used as cache key).
        file_path: Path to the CSV or Excel file on disk.

    Returns:
        A DuckDB connection with the ``data`` table loaded.

    Raises:
        FileProcessingError: If the file cannot be read or loaded into DuckDB.
    """
    with _connections_lock:
        if dataset_id in _duckdb_connections:
            return _duckdb_connections[dataset_id]

        try:
            path = Path(file_path)
            suffix = path.suffix.lower()

            if suffix == ".csv":
                df = pd.read_csv(file_path)
            elif suffix in (".xlsx", ".xls"):
                df = pd.read_excel(file_path)
            else:
                raise FileProcessingError(
                    f"Unsupported file type '{suffix}' for SQL processing"
                )

            # Sanitize column names to be safe SQL identifiers
            # This prevents LLMs from outputting unescaped unicode (like emojis) in SQL
            clean_columns = []
            for col in df.columns:
                clean_col = str(col)
                clean_col = re.sub(r'[^a-zA-Z0-9_]+', '_', clean_col).strip('_')
                if not clean_col or clean_col[0].isdigit():
                    clean_col = 'col_' + clean_col
                base_col = clean_col
                counter = 1
                while clean_col in clean_columns:
                    clean_col = f"{base_col}_{counter}"
                    counter += 1
                clean_columns.append(clean_col)
            df.columns = clean_columns

            conn = duckdb.connect(database=":memory:")
            conn.register("data", df)
            _duckdb_connections[dataset_id] = conn
            logger.info(
                "DuckDB connection created for dataset %s with %d rows, %d columns",
                dataset_id,
                len(df),
                len(df.columns),
            )
            return conn
        except FileProcessingError:
            raise
        except Exception as exc:
            raise FileProcessingError(
                f"Failed to load file into DuckDB: {exc}"
            ) from exc


def extract_schema(dataset_id: str, file_path: str) -> dict:
    """Extract schema information and sample rows from a loaded dataset.

    Args:
        dataset_id: Unique identifier for the dataset.
        file_path: Path to the file (used to load if not already cached).

    Returns:
        A dict with keys:
            columns – list of ``{name, type}`` dicts
            sample_rows – up to 3 sample rows as list of dicts
            row_count – total number of rows

    Raises:
        FileProcessingError: If schema extraction fails.
    """
    try:
        conn = get_connection(dataset_id, file_path)

        # Column names and types
        describe_result = conn.execute("DESCRIBE data").fetchall()
        columns = [{"name": row[0], "type": row[1]} for row in describe_result]

        # Sample rows
        sample_result = conn.execute("SELECT * FROM data LIMIT 3").fetchall()
        col_names = [desc[0] for desc in describe_result]
        sample_rows = [
            dict(zip(col_names, row, strict=False)) for row in sample_result
        ]

        # Total row count
        count_result = conn.execute("SELECT COUNT(*) FROM data").fetchone()
        row_count = count_result[0] if count_result else 0

        return {
            "columns": columns,
            "sample_rows": sample_rows,
            "row_count": row_count,
        }
    except FileProcessingError:
        raise
    except Exception as exc:
        raise FileProcessingError(
            f"Failed to extract schema for dataset {dataset_id}: {exc}"
        ) from exc


def _extract_sql_from_response(text: str) -> str:
    """Extract SQL from an LLM response that may contain ```sql ... ``` blocks.

    If a fenced code block is found the content inside is returned;
    otherwise the whole text is returned stripped of leading/trailing
    whitespace.
    """
    pattern = r"```sql\s*(.*?)\s*```"
    matches = re.findall(pattern, text, re.DOTALL | re.IGNORECASE)
    if matches:
        return matches[-1].strip()

    # Fallback: try generic code block
    pattern = r"```\s*(.*?)\s*```"
    matches = re.findall(pattern, text, re.DOTALL)
    if matches:
        return matches[-1].strip()

    # Last resort: return the full text, stripped
    return text.strip()


def generate_and_execute(
    dataset_id: str,
    file_path: str,
    question: str,
    llm_provider: LLMProvider,
) -> dict:
    """Generate SQL from a natural-language question and execute it.

    The workflow:
    1. Extract schema information from the dataset.
    2. Ask the LLM to write DuckDB-compatible SQL for the question.
    3. Parse and execute the SQL.
    4. Ask the LLM to produce a natural-language answer from the result.

    Args:
        dataset_id: Unique identifier for the dataset.
        file_path: Path to the source file.
        question: The user's natural-language question.
        llm_provider: The LLM provider to use for SQL generation and answering.

    Returns:
        A dict with keys:
            answer – natural-language answer string
            sql_query – the generated SQL string
            result_table – the query result as a list of dicts

    Raises:
        FileProcessingError: If schema extraction or SQL execution fails.
        LLMError: If an LLM call fails.
    """
    # Step 1 — extract schema
    schema_info = extract_schema(dataset_id, file_path)

    columns_desc = "\n".join(
        f"  - {col['name']} ({col['type']})" for col in schema_info["columns"]
    )
    sample_rows_json = json.dumps(schema_info["sample_rows"], default=str, indent=2)
    row_count = schema_info["row_count"]

    # Step 2 — build SQL generation prompt
    sql_prompt = (
        "You are a DuckDB SQL expert. Given the following table schema and sample data, "
        "write a single DuckDB-compatible SQL query to answer the user's question.\n\n"
        f"Table name: data\n"
        f"Total rows: {row_count}\n"
        f"Columns:\n{columns_desc}\n\n"
        f"Sample rows:\n{sample_rows_json}\n\n"
        f"User question: {question}\n\n"
        "Rules:\n"
        "- Return ONLY the SQL query inside a ```sql ... ``` code block.\n"
        "- Do not include any explanation or commentary.\n"
        "- Use only DuckDB-compatible SQL syntax.\n"
        "- The table is named 'data'.\n"
        "- Handle NULL values and edge cases gracefully.\n"
        "- If the question cannot be answered from the data, write a query that returns an empty result set."
    )

    sql_response = llm_provider.ask(prompt=sql_prompt)
    sql_query = _extract_sql_from_response(sql_response)

    # Validate that the query is not empty
    if not sql_query:
        raise LLMError("LLM returned an empty SQL query")

    # Step 3 — execute SQL
    try:
        conn = get_connection(dataset_id, file_path)
        query_result = conn.execute(sql_query)
        col_names = [desc[0] for desc in query_result.description]
        rows = query_result.fetchall()
        result_table = [
            dict(zip(col_names, row, strict=False)) for row in rows
        ]
    except Exception as exc:
        logger.error("SQL execution failed: %s\nQuery: %s", exc, sql_query)
        raise FileProcessingError(f"SQL execution failed: {exc}") from exc

    # Step 4 — generate natural-language answer
    result_json = json.dumps(result_table, default=str, indent=2)
    answer_prompt = (
        "You are a helpful data analyst. Given the user's question, the SQL query that was "
        "generated, and the query results, provide a clear and concise natural-language answer.\n\n"
        f"User question: {question}\n\n"
        f"SQL query: {sql_query}\n\n"
        f"Query results:\n{result_json}\n\n"
        "Instructions:\n"
        "- Answer in the SAME LANGUAGE as the user's question.\n"
        "- Reference specific numbers and values from the results.\n"
        "- If the results are empty, explain that the query returned no data.\n"
        "- Do not mention the SQL query in your answer unless it helps explain the result.\n"
        "- Format numbers with commas for readability when appropriate."
    )

    answer = llm_provider.ask(prompt=answer_prompt)

    return {
        "answer": answer,
        "sql_query": sql_query,
        "result_table": result_table,
    }


def generate_and_execute_stream(
    dataset_id: str,
    file_path: str,
    question: str,
    llm_provider: LLMProvider,
) -> dict:
    """Generate SQL from a natural-language question, execute it, and return
    the intermediate results needed for streaming the answer.

    This performs the same steps as ``generate_and_execute`` up through SQL
    execution (steps 1–3), then returns the SQL result together with the
    answer prompt that should be fed to the LLM for streaming.

    The caller is responsible for invoking the LLM (either via ``.ask()`` or
    ``.stream()``) with the returned ``answer_prompt``.

    Args:
        dataset_id: Unique identifier for the dataset.
        file_path: Path to the source file.
        question: The user's natural-language question.
        llm_provider: The LLM provider to use for SQL generation.

    Returns:
        A dict with keys:
            sql_query – the generated SQL string
            result_table – the query result as a list of dicts
            answer_prompt – the prompt to send to the LLM for answer generation

    Raises:
        FileProcessingError: If schema extraction or SQL execution fails.
        LLMError: If an LLM call fails.
    """
    # Step 1 — extract schema
    schema_info = extract_schema(dataset_id, file_path)

    columns_desc = "\n".join(
        f"  - {col['name']} ({col['type']})" for col in schema_info["columns"]
    )
    sample_rows_json = json.dumps(schema_info["sample_rows"], default=str, indent=2)
    row_count = schema_info["row_count"]

    # Step 2 — build SQL generation prompt
    sql_prompt = (
        "You are a DuckDB SQL expert. Given the following table schema and sample data, "
        "write a single DuckDB-compatible SQL query to answer the user's question.\n\n"
        f"Table name: data\n"
        f"Total rows: {row_count}\n"
        f"Columns:\n{columns_desc}\n\n"
        f"Sample rows:\n{sample_rows_json}\n\n"
        f"User question: {question}\n\n"
        "Rules:\n"
        "- Return ONLY the SQL query inside a ```sql ... ``` code block.\n"
        "- Do not include any explanation or commentary.\n"
        "- Use only DuckDB-compatible SQL syntax.\n"
        "- The table is named 'data'.\n"
        "- Handle NULL values and edge cases gracefully.\n"
        "- If the question cannot be answered from the data, write a query that returns an empty result set."
    )

    sql_response = llm_provider.ask(prompt=sql_prompt)
    sql_query = _extract_sql_from_response(sql_response)

    # Validate that the query is not empty
    if not sql_query:
        raise LLMError("LLM returned an empty SQL query")

    # Step 3 — execute SQL
    try:
        conn = get_connection(dataset_id, file_path)
        query_result = conn.execute(sql_query)
        col_names = [desc[0] for desc in query_result.description]
        rows = query_result.fetchall()
        result_table = [
            dict(zip(col_names, row, strict=False)) for row in rows
        ]
    except Exception as exc:
        logger.error("SQL execution failed: %s\nQuery: %s", exc, sql_query)
        raise FileProcessingError(f"SQL execution failed: {exc}") from exc

    # Step 4 — build the answer prompt (but do NOT call the LLM)
    result_json = json.dumps(result_table, default=str, indent=2)
    answer_prompt = (
        "You are a helpful data analyst. Given the user's question, the SQL query that was "
        "generated, and the query results, provide a clear and concise natural-language answer.\n\n"
        f"User question: {question}\n\n"
        f"SQL query: {sql_query}\n\n"
        f"Query results:\n{result_json}\n\n"
        "Instructions:\n"
        "- Answer in the SAME LANGUAGE as the user's question.\n"
        "- Reference specific numbers and values from the results.\n"
        "- If the results are empty, explain that the query returned no data.\n"
        "- Do not mention the SQL query in your answer unless it helps explain the result.\n"
        "- Format numbers with commas for readability when appropriate."
    )

    return {
        "sql_query": sql_query,
        "result_table": result_table,
        "answer_prompt": answer_prompt,
    }


def close_connection(dataset_id: str) -> None:
    """Close and remove the DuckDB connection for a dataset.

    If no connection exists for *dataset_id* this is a no-op.
    """
    with _connections_lock:
        conn = _duckdb_connections.pop(dataset_id, None)
        if conn is not None:
            try:
                conn.close()
                logger.info("DuckDB connection closed for dataset %s", dataset_id)
            except Exception as exc:
                logger.warning(
                    "Error closing DuckDB connection for dataset %s: %s",
                    dataset_id,
                    exc,
                )


def close_all_connections() -> None:
    """Close every open DuckDB connection and clear the cache."""
    with _connections_lock:
        for dataset_id, conn in list(_duckdb_connections.items()):
            try:
                conn.close()
            except Exception as exc:
                logger.warning(
                    "Error closing DuckDB connection for dataset %s: %s",
                    dataset_id,
                    exc,
                )
        _duckdb_connections.clear()
        logger.info("All DuckDB connections closed")
