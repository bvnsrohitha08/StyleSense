"""Stable function interface for the RAG embedding manager."""

import numpy as np

from app.embeddings.embedding_manager import get_embedding_manager


def embed_passages(texts: list[str]) -> np.ndarray:
    return get_embedding_manager().embed_passages(texts)


def embed_query(text: str) -> np.ndarray:
    return get_embedding_manager().embed_query(text)
