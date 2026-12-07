"""Shared-knowledge retrieval with score filtering and source metadata."""

from __future__ import annotations

from typing import Any

from app.config import AI_EMBEDDING_MODEL, RAG_MIN_SCORE, RAG_TOP_K
from app.embeddings.text_embeddings import embed_query
from app.rag.vector_store import FaissVectorStore


class FashionRetriever:
    def __init__(self, store: FaissVectorStore) -> None:
        self.store = store

    def retrieve(self, query: str, *, limit: int = RAG_TOP_K) -> list[dict[str, Any]]:
        if not query.strip() or limit < 1:
            return []
        candidates = self.store.search(embed_query(query), limit)
        return [item for item in candidates if item["score"] >= RAG_MIN_SCORE]

    @property
    def embedding_model(self) -> str:
        return AI_EMBEDDING_MODEL
