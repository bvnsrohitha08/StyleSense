"""Local text embeddings used by the shared fashion RAG index."""

from __future__ import annotations

from functools import lru_cache

import numpy as np

from app.config import AI_EMBEDDING_MODEL
from app.config import AI_SERVICE_ROOT


@lru_cache(maxsize=1)
def _load_model():
    try:
        from fastembed import TextEmbedding
    except ImportError as exc:  # pragma: no cover - guarded by requirements
        raise RuntimeError("Install the AI-service requirements to enable RAG.") from exc
    cache_dir = AI_SERVICE_ROOT / ".cache" / "fastembed"
    cache_dir.mkdir(parents=True, exist_ok=True)
    return TextEmbedding(model_name=AI_EMBEDDING_MODEL, cache_dir=str(cache_dir))


def embed_passages(texts: list[str]) -> np.ndarray:
    if not texts:
        return np.empty((0, 384), dtype=np.float32)
    rows = list(_load_model().passage_embed(texts))
    vectors = np.asarray(rows, dtype=np.float32)
    if vectors.ndim != 2 or vectors.shape[0] != len(texts):
        raise RuntimeError("Embedding model returned an invalid passage matrix.")
    return _normalize(vectors)


def embed_query(text: str) -> np.ndarray:
    rows = list(_load_model().query_embed(text))
    vectors = np.asarray(rows, dtype=np.float32)
    if vectors.shape != (1, 384):
        raise RuntimeError("Embedding model must return 384-dimensional query vectors.")
    return _normalize(vectors)


def _normalize(vectors: np.ndarray) -> np.ndarray:
    if not np.isfinite(vectors).all():
        raise RuntimeError("Embedding model returned a non-finite vector.")
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return np.ascontiguousarray(vectors / norms, dtype=np.float32)
