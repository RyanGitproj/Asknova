"""FAISS-based semantic search and answer generation for PDF files.

This module handles:
- PDF text extraction with page tracking
- Text chunking with overlap
- Embedding generation using sentence-transformers
- FAISS index creation, persistence, and search
- LLM-powered answer generation with source citations
"""

import json
import logging
from pathlib import Path

import faiss
import fitz  # PyMuPDF
import numpy as np

from app.config import settings
from app.exceptions import FileProcessingError, LLMError
from app.services.llm_service import LLMProvider

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Module-level cache for the embedding model (lazy-loaded, singleton)
# ---------------------------------------------------------------------------
_embedding_model = None

# Ensure the FAISS index directory exists on module import
Path(settings.FAISS_INDEX_PATH).mkdir(parents=True, exist_ok=True)


def get_embedding_model():
    """Return a cached SentenceTransformer embedding model instance.

    The model is lazy-loaded on first access and then reused for all
    subsequent calls.

    Returns:
        A ``sentence_transformers.SentenceTransformer`` instance.

    Raises:
        FileProcessingError: If the embedding model cannot be loaded.
    """
    global _embedding_model
    if _embedding_model is not None:
        return _embedding_model

    try:
        from sentence_transformers import SentenceTransformer

        _embedding_model = SentenceTransformer(settings.EMBEDDINGS_MODEL)
        logger.info("Loaded embedding model: %s", settings.EMBEDDINGS_MODEL)
        return _embedding_model
    except Exception as exc:
        raise FileProcessingError(
            f"Failed to load embedding model '{settings.EMBEDDINGS_MODEL}': {exc}"
        ) from exc


# ---------------------------------------------------------------------------
# Text chunking helpers
# ---------------------------------------------------------------------------

def _chunk_text(text: str, chunk_size: int = 2000, overlap: int = 200) -> list[str]:
    """Split *text* into character-based chunks with overlap.

    Args:
        text: The full text to chunk.
        chunk_size: Approximate number of characters per chunk (~500 tokens).
        overlap: Number of characters to overlap between chunks.

    Returns:
        A list of text chunks.
    """
    if not text:
        return []

    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        start += chunk_size - overlap

    return chunks


# ---------------------------------------------------------------------------
# PDF processing
# ---------------------------------------------------------------------------

def process_pdf(dataset_id: str, file_path: str) -> dict:
    """Extract text from a PDF, chunk it, embed it, and build a FAISS index.

    The FAISS index and metadata are persisted to disk under
    ``settings.FAISS_INDEX_PATH``.

    Args:
        dataset_id: Unique identifier for the dataset.
        file_path: Path to the PDF file on disk.

    Returns:
        A dict with keys:
            page_count – number of pages in the PDF
            chunk_count – number of text chunks created

    Raises:
        FileProcessingError: If PDF processing fails at any step.
    """
    try:
        # Step 1 — extract text with page numbers
        doc = fitz.open(file_path)
        pages_text: list[dict] = []  # [{text, page}, ...]

        for page_num in range(len(doc)):
            page = doc[page_num]
            text = page.get_text("text").strip()
            if text:
                pages_text.append({"text": text, "page": page_num + 1})

        page_count = len(doc)
        doc.close()

        if not pages_text:
            raise FileProcessingError(
                f"PDF file contains no extractable text: {file_path}"
            )

        # Step 2 — chunk each page's text, tracking which page each chunk belongs to
        all_chunks: list[dict] = []  # [{text, page}, ...]
        for page_info in pages_text:
            chunks = _chunk_text(page_info["text"])
            for chunk in chunks:
                all_chunks.append({"text": chunk, "page": page_info["page"]})

        chunk_count = len(all_chunks)
        if chunk_count == 0:
            raise FileProcessingError(
                f"No text chunks produced from PDF: {file_path}"
            )

        logger.info(
            "PDF processed: %d pages, %d chunks for dataset %s",
            page_count,
            chunk_count,
            dataset_id,
        )

        # Step 3 — embed all chunks
        model = get_embedding_model()
        texts = [c["text"] for c in all_chunks]
        embeddings = model.encode(texts, show_progress_bar=False, normalize_embeddings=True)
        embeddings_np = np.array(embeddings, dtype=np.float32)

        # Step 4 — create and populate FAISS index
        dimension = embeddings_np.shape[1]
        index = faiss.IndexFlatIP(dimension)  # inner product (cosine similarity with normalized vectors)
        index.add(embeddings_np)

        # Step 5 — persist index and metadata
        index_path = Path(settings.FAISS_INDEX_PATH) / f"{dataset_id}.faiss"
        meta_path = Path(settings.FAISS_INDEX_PATH) / f"{dataset_id}_meta.json"

        faiss.write_index(index, str(index_path))

        metadata = [
            {"text": c["text"], "page": c["page"]}
            for c in all_chunks
        ]
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(metadata, f, ensure_ascii=False)

        logger.info(
            "FAISS index saved: %s (%d vectors, dim=%d)",
            index_path,
            chunk_count,
            dimension,
        )

        return {"page_count": page_count, "chunk_count": chunk_count}

    except FileProcessingError:
        raise
    except Exception as exc:
        raise FileProcessingError(
            f"Failed to process PDF for dataset {dataset_id}: {exc}"
        ) from exc


# ---------------------------------------------------------------------------
# PDF querying
# ---------------------------------------------------------------------------

def query_pdf(
    dataset_id: str,
    question: str,
    llm_provider: LLMProvider,
    top_k: int = 5,
) -> dict:
    """Search a PDF's FAISS index for relevant passages and generate an answer.

    Args:
        dataset_id: Unique identifier for the dataset.
        question: The user's question.
        llm_provider: The LLM provider to use for answer generation.
        top_k: Number of top passages to retrieve.

    Returns:
        A dict with keys:
            answer – natural-language answer string with citations
            source_passages – list of ``{text, page, score}`` dicts

    Raises:
        FileProcessingError: If index loading or search fails.
        LLMError: If the LLM call fails.
    """
    try:
        # Step 1 — load FAISS index and metadata
        index_path = Path(settings.FAISS_INDEX_PATH) / f"{dataset_id}.faiss"
        meta_path = Path(settings.FAISS_INDEX_PATH) / f"{dataset_id}_meta.json"

        if not index_path.exists() or not meta_path.exists():
            raise FileProcessingError(
                f"FAISS index not found for dataset {dataset_id}. "
                "The PDF may not have been processed yet."
            )

        index = faiss.read_index(str(index_path))
        with open(meta_path, "r", encoding="utf-8") as f:
            metadata = json.load(f)

        # Step 2 — embed question and search
        model = get_embedding_model()
        question_embedding = model.encode(
            [question], show_progress_bar=False, normalize_embeddings=True
        )
        question_np = np.array(question_embedding, dtype=np.float32)

        scores, indices = index.search(question_np, top_k)

        # Step 3 — collect source passages
        source_passages = []
        context_parts = []
        for rank, (score, idx) in enumerate(zip(scores[0], indices[0])):
            if idx == -1:
                continue
            meta = metadata[idx]
            passage = {
                "text": meta["text"],
                "page": meta["page"],
                "score": float(score),
            }
            source_passages.append(passage)
            context_parts.append(
                f"[Page {meta['page']}] {meta['text']}"
            )

        if not source_passages:
            return {
                "answer": "I could not find any relevant passages in the document to answer your question.",
                "source_passages": [],
            }

        context_text = "\n\n---\n\n".join(context_parts)

        # Step 4 — generate answer with citations
        answer_prompt = (
            "You are a helpful research assistant. Answer the user's question based on the "
            "provided context passages extracted from a PDF document. Cite the page number(s) "
            "where the information comes from.\n\n"
            f"Context passages:\n{context_text}\n\n"
            f"User question: {question}\n\n"
            "Instructions:\n"
            "- Answer in the SAME LANGUAGE as the user's question.\n"
            "- Answer the question based ONLY on the provided context.\n"
            "- If the context does not contain enough information, say so honestly.\n"
            "- Cite page numbers like [Page X] when referencing specific information.\n"
            "- Be concise but thorough.\n"
            "- Do not make up information not present in the context."
        )

        answer = llm_provider.ask(prompt=answer_prompt)

        return {
            "answer": answer,
            "source_passages": source_passages,
        }

    except (FileProcessingError, LLMError):
        raise
    except Exception as exc:
        raise FileProcessingError(
            f"Failed to query PDF for dataset {dataset_id}: {exc}"
        ) from exc


def retrieve_passages(
    dataset_id: str,
    question: str,
    top_k: int = 5,
) -> dict:
    """Search a PDF's FAISS index for relevant passages without generating an answer.

    This performs the same retrieval steps as ``query_pdf`` (load index, embed
    question, search), then returns the source passages together with the
    answer prompt that should be fed to the LLM for streaming.

    The caller is responsible for invoking the LLM (either via ``.ask()`` or
    ``.stream()``) with the returned ``answer_prompt``.

    Args:
        dataset_id: Unique identifier for the dataset.
        question: The user's question.
        top_k: Number of top passages to retrieve.

    Returns:
        A dict with keys:
            source_passages – list of ``{text, page, score}`` dicts
            answer_prompt – the prompt to send to the LLM for answer generation

    Raises:
        FileProcessingError: If index loading or search fails.
    """
    try:
        # Step 1 — load FAISS index and metadata
        index_path = Path(settings.FAISS_INDEX_PATH) / f"{dataset_id}.faiss"
        meta_path = Path(settings.FAISS_INDEX_PATH) / f"{dataset_id}_meta.json"

        if not index_path.exists() or not meta_path.exists():
            raise FileProcessingError(
                f"FAISS index not found for dataset {dataset_id}. "
                "The PDF may not have been processed yet."
            )

        index = faiss.read_index(str(index_path))
        with open(meta_path, "r", encoding="utf-8") as f:
            metadata = json.load(f)

        # Step 2 — embed question and search
        model = get_embedding_model()
        question_embedding = model.encode(
            [question], show_progress_bar=False, normalize_embeddings=True
        )
        question_np = np.array(question_embedding, dtype=np.float32)

        scores, indices = index.search(question_np, top_k)

        # Step 3 — collect source passages
        source_passages = []
        context_parts = []
        for rank, (score, idx) in enumerate(zip(scores[0], indices[0])):
            if idx == -1:
                continue
            meta = metadata[idx]
            passage = {
                "text": meta["text"],
                "page": meta["page"],
                "score": float(score),
            }
            source_passages.append(passage)
            context_parts.append(
                f"[Page {meta['page']}] {meta['text']}"
            )

        if not source_passages:
            return {
                "source_passages": [],
                "answer_prompt": None,
            }

        context_text = "\n\n---\n\n".join(context_parts)

        # Step 4 — build the answer prompt (but do NOT call the LLM)
        answer_prompt = (
            "You are a helpful research assistant. Answer the user's question based on the "
            "provided context passages extracted from a PDF document. Cite the page number(s) "
            "where the information comes from.\n\n"
            f"Context passages:\n{context_text}\n\n"
            f"User question: {question}\n\n"
            "Instructions:\n"
            "- Answer in the SAME LANGUAGE as the user's question.\n"
            "- Answer the question based ONLY on the provided context.\n"
            "- If the context does not contain enough information, say so honestly.\n"
            "- Cite page numbers like [Page X] when referencing specific information.\n"
            "- Be concise but thorough.\n"
            "- Do not make up information not present in the context."
        )

        return {
            "source_passages": source_passages,
            "answer_prompt": answer_prompt,
        }

    except FileProcessingError:
        raise
    except Exception as exc:
        raise FileProcessingError(
            f"Failed to retrieve passages for dataset {dataset_id}: {exc}"
        ) from exc
