"""Validate and atomically ingest the complete local approved corpus into FAISS."""

from __future__ import annotations

import argparse

from app.config import RAG_INDEX_DIR
from app.rag.document_loader import load_documents
from app.rag.ingestion_pipeline import RAGPipeline
from scripts.validate_knowledge import main as validate_corpus


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--replace-existing",
        action="store_true",
        help="confirm replacement of the full shared AI-service index",
    )
    args = parser.parse_args()
    if (RAG_INDEX_DIR / "manifest.json").exists() and not args.replace_existing:
        parser.error("an index exists; pass --replace-existing after reviewing replacement scope")
    validate_corpus()
    documents = load_documents()
    if not documents:
        raise SystemExit("No non-empty knowledge documents were loaded")
    pipeline = RAGPipeline()
    result = pipeline.ingest(documents)
    print(
        f"Indexed {result.document_count} documents into {result.chunk_count} chunks "
        f"with {result.embedding_model}; FAISS now contains {pipeline.store.count()} chunks."
    )
    print(f"Index location (gitignored): {RAG_INDEX_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
