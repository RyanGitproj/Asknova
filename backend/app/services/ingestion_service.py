"""File ingestion service — detects file type, parses CSV/Excel/PDF,
and routes to the appropriate processing pipeline.

This module provides a two-step process for file ingestion:
1. ``detect_and_prepare`` — lightweight detection of file type and basic metadata.
2. ``process_pdf_content`` — heavy processing of PDF content (FAISS indexing).
"""

import json
import logging
from pathlib import Path

import pandas as pd

from app.config import settings
from app.exceptions import FileProcessingError
from app.services import rag_service

logger = logging.getLogger(__name__)

_ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls", ".pdf"}


def _validate_file_size(file_path: str) -> None:
    """Raise FileProcessingError if the file exceeds the configured size limit.

    Args:
        file_path: Path to the file on disk.

    Raises:
        FileProcessingError: If the file is too large or cannot be accessed.
    """
    try:
        size_bytes = Path(file_path).stat().st_size
        size_mb = size_bytes / (1024 * 1024)
        if size_mb > settings.MAX_FILE_SIZE_MB:
            raise FileProcessingError(
                f"File size ({size_mb:.1f} MB) exceeds the maximum allowed "
                f"({settings.MAX_FILE_SIZE_MB} MB)"
            )
    except FileProcessingError:
        raise
    except Exception as exc:
        raise FileProcessingError(f"Cannot check file size: {exc}") from exc


def _pandas_dtype_to_generic(dtype) -> str:
    """Map a pandas dtype to a human-friendly type string."""
    dtype_str = str(dtype).lower()
    if "int" in dtype_str:
        return "INTEGER"
    if "float" in dtype_str:
        return "FLOAT"
    if "datetime" in dtype_str or "date" in dtype_str:
        return "DATETIME"
    if "bool" in dtype_str:
        return "BOOLEAN"
    if "timedelta" in dtype_str:
        return "TIMEDELTA"
    return "TEXT"


def detect_and_prepare(file_path: str, original_filename: str) -> dict:
    """Detect the file type and extract basic metadata without heavy processing.

    For CSV/Excel files this reads the data with pandas and extracts column
    info and row count.  For PDF files only the page count is retrieved.

    DuckDB connections are **not** established here; they are created lazily
    by ``sql_service`` on the first query against the dataset.

    Args:
        file_path: Path to the saved file on disk.
        original_filename: The original upload filename (used for extension
            detection and as the display name).

    Returns:
        A dict with keys:
            file_type – "csv", "xlsx", or "pdf"
            name – the display name for the dataset
            row_count – number of rows (CSV/XLSX only, ``None`` for PDF)
            page_count – number of pages (PDF only, ``None`` for CSV/XLSX)
            schema_info – JSON string of column schema (CSV/XLSX), or ``None`` for PDF

    Raises:
        FileProcessingError: If the file type is unsupported, too large,
            or cannot be parsed.
    """
    _validate_file_size(file_path)

    suffix = Path(original_filename).suffix.lower()

    if suffix not in _ALLOWED_EXTENSIONS:
        allowed = ", ".join(sorted(_ALLOWED_EXTENSIONS))
        raise FileProcessingError(
            f"Unsupported file type '{suffix}'. Allowed types: {allowed}"
        )

    display_name = Path(original_filename).stem

    if suffix == ".pdf":
        return _prepare_pdf(file_path, display_name)
    else:
        file_type = "csv" if suffix == ".csv" else "xlsx"
        return _prepare_tabular(file_path, display_name, file_type)


def _prepare_tabular(file_path: str, display_name: str, file_type: str) -> dict:
    """Prepare metadata for a CSV or Excel file using pandas directly."""
    try:
        if file_type == "csv":
            df = pd.read_csv(file_path)
        else:
            df = pd.read_excel(file_path)

        row_count = len(df)
        columns = [
            {"name": col, "type": _pandas_dtype_to_generic(df[col].dtype)}
            for col in df.columns
        ]
        sample_rows = df.head(3).to_dict(orient="records")

        schema_info = json.dumps(
            {"columns": columns, "sample_rows": sample_rows, "row_count": row_count},
            default=str,
        )

        return {
            "file_type": file_type,
            "name": display_name,
            "row_count": row_count,
            "page_count": None,
            "schema_info": schema_info,
        }
    except FileProcessingError:
        raise
    except Exception as exc:
        raise FileProcessingError(
            f"Failed to prepare {file_type} file: {exc}"
        ) from exc


def _prepare_pdf(file_path: str, display_name: str) -> dict:
    """Prepare lightweight metadata for a PDF file (page count only)."""
    try:
        import fitz  # PyMuPDF

        doc = fitz.open(file_path)
        page_count = len(doc)
        doc.close()

        return {
            "file_type": "pdf",
            "name": display_name,
            "row_count": None,
            "page_count": page_count,
            "schema_info": None,
        }
    except Exception as exc:
        raise FileProcessingError(
            f"Failed to prepare PDF file: {exc}"
        ) from exc


def process_pdf_content(dataset_id: str, file_path: str) -> dict:
    """Perform heavy PDF processing — chunking, embedding, and FAISS indexing.

    This is called after the dataset record has been created in the database,
    so the ``dataset_id`` is available as the stable key for the FAISS index.

    Args:
        dataset_id: The UUID (as string) of the dataset record.
        file_path: Path to the PDF file on disk.

    Returns:
        A dict with keys:
            page_count – number of pages in the PDF
            chunk_count – number of text chunks created

    Raises:
        FileProcessingError: If PDF processing fails.
    """
    return rag_service.process_pdf(dataset_id, file_path)
