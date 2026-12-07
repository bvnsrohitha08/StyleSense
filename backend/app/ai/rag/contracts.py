"""Dependency-independent vector index contracts and test-only adapter."""

from __future__ import annotations

from dataclasses import dataclass
import importlib.util
import json
import math
from pathlib import Path
from typing import Protocol, runtime_checkable

EMBEDDING_DIMENSION_DEFAULT = 384
DEFAULT_SIMILARITY_METRIC = "cosine"


class FaissAvailabilityError(RuntimeError):
    """Raised when real FAISS is requested in an environment without FAISS/NumPy."""


def is_faiss_available() -> bool:
    """Return True only when both ``faiss`` and ``numpy`` are importable."""
    return (
        importlib.util.find_spec("faiss") is not None
        and importlib.util.find_spec("numpy") is not None
    )


@dataclass(frozen=True, slots=True)
class VectorSearchHit:
    """Normalized similarity search result returned by a vector index."""

    vector_id: int
    score: float
    namespace: str


@dataclass(frozen=True, slots=True)
class ResolvedChunkResult:
    """Authorized RAG chunk resolved against SQLite metadata."""

    document_id: int
    document_title: str
    document_source: str | None
    chunk_id: int
    chunk_index: int
    chunk_text: str
    index_namespace: str
    vector_id: int
    score: float
    embedding_model: str | None
    is_shared: bool


@runtime_checkable
class VectorIndexProtocol(Protocol):
    """Protocol decoupling SQLite RAG metadata from a specific vector engine."""

    def is_available(self) -> bool: ...

    def add_vectors(
        self,
        namespace: str,
        vector_ids: list[int],
        embeddings: list[list[float]],
    ) -> None: ...

    def search(
        self,
        namespace: str,
        query_embedding: list[float],
        top_k: int = 5,
    ) -> list[VectorSearchHit]: ...

    def remove_vectors(self, namespace: str, vector_ids: list[int]) -> int: ...

    def persist(self, namespace: str | None = None) -> None: ...

    def reload(self, namespace: str | None = None) -> None: ...


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    if len(a) != len(b) or not a:
        raise ValueError("Embedding vectors must have matching non-zero dimensions.")
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


class InMemoryTestVectorIndex:
    """Explicit test-only deterministic vector index (NOT for production use).

    Simulates physically separated namespace stores using pure-Python cosine
    similarity so database synchronization and vector-resolution contracts can
    be tested independently of FAISS installation.
    """

    def __init__(
        self,
        *,
        dimension: int = 4,
        storage_dir: Path | None = None,
        fail_on_add: bool = False,
        fail_on_persist: bool = False,
    ) -> None:
        self.dimension = dimension
        self.storage_dir = storage_dir
        self.fail_on_add = fail_on_add
        self.fail_on_persist = fail_on_persist
        self._namespaces: dict[str, dict[int, list[float]]] = {}

    def is_available(self) -> bool:
        return True

    def add_vectors(
        self,
        namespace: str,
        vector_ids: list[int],
        embeddings: list[list[float]],
    ) -> None:
        if self.fail_on_add:
            raise RuntimeError("Simulated vector index insertion failure.")
        if len(vector_ids) != len(embeddings):
            raise ValueError("vector_ids and embeddings must have equal length.")

        store = self._namespaces.setdefault(namespace, {})
        for vid, vec in zip(vector_ids, embeddings, strict=True):
            if vid < 0:
                raise ValueError("vector_id must be nonnegative.")
            if len(vec) != self.dimension:
                raise ValueError(
                    f"Expected embedding dimension {self.dimension}, got {len(vec)}."
                )
            store[int(vid)] = [float(x) for x in vec]

    def search(
        self,
        namespace: str,
        query_embedding: list[float],
        top_k: int = 5,
    ) -> list[VectorSearchHit]:
        if len(query_embedding) != self.dimension:
            raise ValueError(
                f"Expected query dimension {self.dimension}, got {len(query_embedding)}."
            )
        store = self._namespaces.get(namespace, {})
        scored = [
            VectorSearchHit(
                vector_id=vid,
                score=_cosine_similarity(query_embedding, vec),
                namespace=namespace,
            )
            for vid, vec in store.items()
        ]
        scored.sort(key=lambda hit: (-hit.score, hit.vector_id))
        return scored[: max(0, top_k)]

    def remove_vectors(self, namespace: str, vector_ids: list[int]) -> int:
        store = self._namespaces.get(namespace, {})
        removed = 0
        for vid in vector_ids:
            if vid in store:
                del store[vid]
                removed += 1
        return removed

    def persist(self, namespace: str | None = None) -> None:
        if self.fail_on_persist:
            raise RuntimeError("Simulated vector index persistence failure.")
        if self.storage_dir is None:
            return
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        targets = [namespace] if namespace is not None else list(self._namespaces.keys())
        for ns in targets:
            safe_name = ns.replace(":", "_")
            path = self.storage_dir / f"{safe_name}.json"
            payload = {str(k): v for k, v in self._namespaces.get(ns, {}).items()}
            path.write_text(json.dumps(payload), encoding="utf-8")

    def reload(self, namespace: str | None = None) -> None:
        if self.storage_dir is None or not self.storage_dir.exists():
            return
        if namespace is not None:
            safe_name = namespace.replace(":", "_")
            path = self.storage_dir / f"{safe_name}.json"
            if path.exists():
                raw = json.loads(path.read_text(encoding="utf-8"))
                self._namespaces[namespace] = {int(k): v for k, v in raw.items()}
            return
        for path in self.storage_dir.glob("*.json"):
            ns = path.stem
            raw = json.loads(path.read_text(encoding="utf-8"))
            self._namespaces[ns] = {int(k): v for k, v in raw.items()}
