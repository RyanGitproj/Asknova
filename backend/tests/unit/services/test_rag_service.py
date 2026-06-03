"""Unit tests for the RAG service (PDF processing and querying)."""

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from app.exceptions import FileProcessingError
from app.services import rag_service
from app.services.rag_service import _chunk_text, get_embedding_model
from tests.conftest import MockLLMProvider


# ---------------------------------------------------------------------------
# test_chunk_text
# ---------------------------------------------------------------------------


def test_chunk_text_basic():
    """_chunk_text should split text into overlapping chunks."""
    text = "A" * 5000  # 5000 characters
    chunks = _chunk_text(text, chunk_size=2000, overlap=200)

    assert len(chunks) >= 2
    # First chunk should be ~2000 characters
    assert len(chunks[0]) <= 2000
    # Overlap: end of chunk 0 should appear at the start of chunk 1
    # With chunk_size=2000 and overlap=200, step = 2000 - 200 = 1800
    # So chunk[1] starts at position 1800 in the original text
    # chunk[0][1800:] should equal chunk[1][:200]
    assert chunks[0][1800:] == chunks[1][:200]


def test_chunk_text_short_text():
    """_chunk_text should return a single chunk if text is shorter than chunk_size."""
    text = "Short text"
    chunks = _chunk_text(text, chunk_size=2000, overlap=200)
    assert len(chunks) == 1
    assert chunks[0] == "Short text"


def test_chunk_text_empty_string():
    """_chunk_text should return an empty list for empty text."""
    chunks = _chunk_text("", chunk_size=2000, overlap=200)
    assert chunks == []


def test_chunk_text_none():
    """_chunk_text should return an empty list for None-equivalent falsy text."""
    chunks = _chunk_text("", chunk_size=2000, overlap=200)
    assert chunks == []


def test_chunk_text_custom_params():
    """_chunk_text should respect custom chunk_size and overlap."""
    text = "Word " * 100  # ~500 characters
    chunks = _chunk_text(text, chunk_size=100, overlap=20)
    assert len(chunks) >= 4
    for chunk in chunks:
        assert len(chunk) <= 100


# ---------------------------------------------------------------------------
# test_process_pdf (with mocked PyMuPDF and FAISS)
# ---------------------------------------------------------------------------


def test_process_pdf(tmp_path):
    """process_pdf should extract text, chunk, embed, and save FAISS index."""
    dataset_id = "pdf-test-001"
    pdf_path = str(tmp_path / "test.pdf")

    # Create a minimal PDF file
    pdf_path_obj = tmp_path / "test.pdf"
    pdf_path_obj.write_bytes(_minimal_pdf_bytes())

    # Mock fitz (PyMuPDF)
    mock_page = MagicMock()
    mock_page.get_text.return_value = "This is page text with enough content for chunking."

    mock_doc = MagicMock()
    mock_doc.__len__ = MagicMock(return_value=2)
    mock_doc.__getitem__ = MagicMock(return_value=mock_page)
    mock_doc.close = MagicMock()

    # Mock the embedding model
    mock_model = MagicMock()
    import numpy as np
    fake_embeddings = np.random.rand(2, 384).astype(np.float32)
    mock_model.encode.return_value = fake_embeddings

    with patch("app.services.rag_service.fitz") as mock_fitz, \
         patch("app.services.rag_service.get_embedding_model", return_value=mock_model), \
         patch("app.services.rag_service.faiss") as mock_faiss, \
         patch("app.services.rag_service.settings") as mock_settings:

        mock_fitz.open.return_value = mock_doc
        mock_settings.FAISS_INDEX_PATH = str(tmp_path / "faiss")
        (tmp_path / "faiss").mkdir(parents=True, exist_ok=True)

        mock_index = MagicMock()
        mock_faiss.IndexFlatIP.return_value = mock_index
        mock_faiss.write_index = MagicMock()

        result = rag_service.process_pdf(dataset_id, pdf_path)

    assert result["page_count"] == 2
    assert result["chunk_count"] >= 1


def test_process_pdf_no_text(tmp_path):
    """process_pdf should raise FileProcessingError if PDF has no extractable text."""
    dataset_id = "pdf-no-text"
    pdf_path = str(tmp_path / "empty.pdf")

    # Mock fitz to return pages with no text
    mock_page = MagicMock()
    mock_page.get_text.return_value = ""  # Empty text

    mock_doc = MagicMock()
    mock_doc.__len__ = MagicMock(return_value=1)
    mock_doc.__getitem__ = MagicMock(return_value=mock_page)
    mock_doc.close = MagicMock()

    with patch("app.services.rag_service.fitz") as mock_fitz:
        mock_fitz.open.return_value = mock_doc

        with pytest.raises(FileProcessingError, match="no extractable text"):
            rag_service.process_pdf(dataset_id, pdf_path)


# ---------------------------------------------------------------------------
# test_query_pdf
# ---------------------------------------------------------------------------


def test_query_pdf(tmp_path):
    """query_pdf should search the FAISS index and generate an answer."""
    dataset_id = "query-pdf-001"

    # Create fake FAISS index and metadata files
    faiss_dir = tmp_path / "faiss"
    faiss_dir.mkdir(parents=True, exist_ok=True)

    import numpy as np

    # Write a fake FAISS index
    import faiss
    dimension = 384
    index = faiss.IndexFlatIP(dimension)
    fake_vec = np.random.rand(1, dimension).astype(np.float32)
    index.add(fake_vec)
    faiss.write_index(index, str(faiss_dir / f"{dataset_id}.faiss"))

    # Write metadata
    metadata = [
        {"text": "The company revenue grew 15% in 2024.", "page": 1},
    ]
    meta_path = faiss_dir / f"{dataset_id}_meta.json"
    with open(meta_path, "w") as f:
        json.dump(metadata, f)

    # Mock embedding model
    mock_model = MagicMock()
    question_embedding = np.random.rand(1, dimension).astype(np.float32)
    mock_model.encode.return_value = question_embedding

    mock_provider = MockLLMProvider(
        responses=["Based on the document, revenue grew 15% in 2024 [Page 1]."]
    )

    with patch("app.services.rag_service.get_embedding_model", return_value=mock_model), \
         patch("app.services.rag_service.settings") as mock_settings:
        mock_settings.FAISS_INDEX_PATH = str(faiss_dir)

        result = rag_service.query_pdf(
            dataset_id=dataset_id,
            question="What happened to revenue?",
            llm_provider=mock_provider,
        )

    assert "answer" in result
    assert "source_passages" in result
    assert len(result["source_passages"]) >= 1


def test_query_pdf_missing_index(tmp_path):
    """query_pdf should raise FileProcessingError if the FAISS index is missing."""
    dataset_id = "missing-index"

    with patch("app.services.rag_service.settings") as mock_settings:
        mock_settings.FAISS_INDEX_PATH = str(tmp_path / "nonexistent")

        with pytest.raises(FileProcessingError, match="FAISS index not found"):
            rag_service.query_pdf(
                dataset_id=dataset_id,
                question="anything",
                llm_provider=MockLLMProvider(),
            )


# ---------------------------------------------------------------------------
# test_embedding_model_loading
# ---------------------------------------------------------------------------


def test_embedding_model_loading():
    """get_embedding_model should lazy-load and cache the SentenceTransformer model."""
    import sys

    # Reset the module-level cache before testing
    rag_service._embedding_model = None

    mock_model = MagicMock()
    mock_st_cls = MagicMock(return_value=mock_model)

    # Create a mock sentence_transformers module with SentenceTransformer
    mock_st_module = MagicMock()
    mock_st_module.SentenceTransformer = mock_st_cls

    # Install the mock module so the `from sentence_transformers import SentenceTransformer`
    # inside get_embedding_model() resolves to our mock.
    original_module = sys.modules.get("sentence_transformers")
    sys.modules["sentence_transformers"] = mock_st_module

    try:
        with patch("app.services.rag_service.settings") as mock_settings:
            mock_settings.EMBEDDINGS_MODEL = "mock-model"

            model = get_embedding_model()
            assert model is mock_model
            mock_st_cls.assert_called_once_with("mock-model")

            # Second call should return the same cached instance
            model2 = get_embedding_model()
            assert model2 is mock_model
            assert mock_st_cls.call_count == 1  # Not called again
    finally:
        # Restore original module
        if original_module is not None:
            sys.modules["sentence_transformers"] = original_module
        else:
            sys.modules.pop("sentence_transformers", None)
        rag_service._embedding_model = None


def test_embedding_model_loading_failure():
    """get_embedding_model should raise FileProcessingError if loading fails."""
    import sys

    rag_service._embedding_model = None

    # Create a mock module where SentenceTransformer raises on call
    mock_st_module = MagicMock()
    mock_st_module.SentenceTransformer = MagicMock(side_effect=RuntimeError("no model"))

    original_module = sys.modules.get("sentence_transformers")
    sys.modules["sentence_transformers"] = mock_st_module

    try:
        with patch("app.services.rag_service.settings") as mock_settings:
            mock_settings.EMBEDDINGS_MODEL = "bad-model"

            with pytest.raises(FileProcessingError, match="Failed to load embedding model"):
                get_embedding_model()
    finally:
        if original_module is not None:
            sys.modules["sentence_transformers"] = original_module
        else:
            sys.modules.pop("sentence_transformers", None)
        rag_service._embedding_model = None


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------


def _minimal_pdf_bytes() -> bytes:
    """Return bytes for a minimal valid PDF file."""
    return b"""%PDF-1.4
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
