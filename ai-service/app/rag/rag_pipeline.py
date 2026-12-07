"""Public RAG operations used by API routes and the fashion assistant."""

from app.rag.context_builder import build_retrieved_context
from app.rag.ingestion_pipeline import get_rag_pipeline

__all__ = ["build_retrieved_context", "get_rag_pipeline"]
