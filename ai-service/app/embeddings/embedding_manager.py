"""Single, dimension-checked FastEmbed manager for RAG passage/query vectors."""

from __future__ import annotations

from functools import lru_cache
import os
from pathlib import Path

import numpy as np

from app.config import AI_EMBEDDING_DIMENSION, AI_SERVICE_ROOT
from app.llm.model_registry import EMBEDDING_MODEL


class EmbeddingManager:
    """Lazy FastEmbed loader with normalized, FAISS-ready float32 vectors."""

    def __init__(self) -> None:
        try:
            from fastembed import TextEmbedding
        except ImportError as exc:  # pragma: no cover - guarded by requirements
            raise RuntimeError("Install AI-service requirements to enable embeddings.") from exc

        try:
            model_dimension = TextEmbedding.get_embedding_size(EMBEDDING_MODEL)
        except ValueError as exc:
            raise RuntimeError(f"Unsupported embedding model: {EMBEDDING_MODEL}") from exc
        if model_dimension != AI_EMBEDDING_DIMENSION:
            raise RuntimeError(
                f"Embedding model {EMBEDDING_MODEL} returns {model_dimension} dimensions, "
                f"but AI_EMBEDDING_DIMENSION is {AI_EMBEDDING_DIMENSION}."
            )

        configured_cache = os.getenv("FASTEMBED_CACHE_PATH", "").strip()
        cache_dir = (
            Path(configured_cache)
            if configured_cache
            else AI_SERVICE_ROOT / ".cache" / "fastembed"
        )
        cache_dir.mkdir(parents=True, exist_ok=True)
        self._model = TextEmbedding(
            model_name=EMBEDDING_MODEL,
            cache_dir=str(cache_dir),
        )
        self.model_name = EMBEDDING_MODEL
        self.dimension = AI_EMBEDDING_DIMENSION

    def embed_passages(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.empty((0, self.dimension), dtype=np.float32)
        vectors = np.asarray(list(self._model.passage_embed(texts)), dtype=np.float32)
        if vectors.shape != (len(texts), self.dimension):
            raise RuntimeError("Embedding model returned an invalid passage matrix.")
        return _normalize(vectors)

    def embed_query(self, text: str) -> np.ndarray:
        vectors = np.asarray(list(self._model.query_embed(text)), dtype=np.float32)
        if vectors.shape != (1, self.dimension):
            raise RuntimeError("Embedding model returned an invalid query vector.")
        return _normalize(vectors)


@lru_cache(maxsize=1)
def get_embedding_manager() -> EmbeddingManager:
    return EmbeddingManager()


def _normalize(vectors: np.ndarray) -> np.ndarray:
    if not np.isfinite(vectors).all():
        raise RuntimeError("Embedding model returned a non-finite vector.")
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return np.ascontiguousarray(vectors / norms, dtype=np.float32)
