"""Container entrypoint: verify or initialize shared FAISS RAG index before starting Uvicorn."""

from __future__ import annotations

import logging
import os
import sys

from app.config import AI_EMBEDDING_MODEL, RAG_INDEX_DIR
from app.embeddings.embedding_manager import get_embedding_manager
from app.rag.document_loader import load_documents
from app.rag.ingestion_pipeline import RAGPipeline
from scripts.validate_knowledge import main as validate_corpus

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("stylesense.ai.startup")


def ensure_shared_rag_ready() -> None:
    """Reuse an existing valid FAISS index or build it cleanly from validated datasets."""
    pipeline = RAGPipeline()
    pipeline.store.load()
    existing_chunks = pipeline.store.count()

    if existing_chunks > 0:
        logger.info(
            "Reusing existing FAISS index at %s (%s chunks, model=%s).",
            RAG_INDEX_DIR,
            existing_chunks,
            AI_EMBEDDING_MODEL,
        )
    else:
        logger.info(
            "No existing FAISS index found at %s; validating knowledge corpus...",
            RAG_INDEX_DIR,
        )
        validate_corpus()
        documents = load_documents()
        if not documents:
            raise RuntimeError("No non-empty knowledge documents found for RAG initialization.")
        result = pipeline.ingest(documents)
        logger.info(
            "Initialized FAISS index at %s: %s documents -> %s chunks (model=%s).",
            RAG_INDEX_DIR,
            result.document_count,
            result.chunk_count,
            result.embedding_model,
        )

    # Pre-warm FastEmbed model cache so the first live request does not stall downloading weights
    manager = get_embedding_manager()
    logger.info("FastEmbed ready (model=%s, dimension=%s).", manager.model_name, manager.dimension)


def main() -> int:
    try:
        ensure_shared_rag_ready()
    except Exception as exc:
        logger.error("AI service startup initialization failed: %s", exc)
        return 1

    raw_port = os.getenv("PORT", "8002").strip()
    try:
        port = int(raw_port)
    except ValueError:
        logger.error("Invalid PORT value: %r", raw_port)
        return 1

    cmd = [
        sys.executable,
        "-m",
        "uvicorn",
        "app.main:app",
        "--host",
        "0.0.0.0",
        "--port",
        str(port),
    ]
    logger.info("Starting Uvicorn on 0.0.0.0:%s", port)
    if os.name == "posix":
        os.execvp(sys.executable, cmd)
    import subprocess

    return subprocess.call(cmd)


if __name__ == "__main__":
    raise SystemExit(main())
