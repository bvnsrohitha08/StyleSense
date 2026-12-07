"""Persistent shared FAISS vector index with a JSON chunk metadata sidecar."""

from __future__ import annotations

import json
import os
import tempfile
import threading
import uuid
from pathlib import Path
from typing import Any

import faiss
import numpy as np

from app.config import AI_EMBEDDING_DIMENSION, AI_EMBEDDING_MODEL


class FaissVectorStore:
    def __init__(
        self,
        directory: Path,
        dimension: int = AI_EMBEDDING_DIMENSION,
    ) -> None:
        self.directory = directory
        self.dimension = dimension
        self.manifest_path = directory / "manifest.json"
        self._lock = threading.RLock()
        self._index = faiss.IndexIDMap2(faiss.IndexFlatIP(dimension))
        self._records: dict[int, dict[str, Any]] = {}
        self._loaded = False
        self._manifest_mtime_ns: int | None = None

    def load(self) -> None:
        with self._lock:
            manifest_mtime_ns = (
                self.manifest_path.stat().st_mtime_ns if self.manifest_path.exists() else None
            )
            if self._loaded and manifest_mtime_ns == self._manifest_mtime_ns:
                return
            self._index = faiss.IndexIDMap2(faiss.IndexFlatIP(self.dimension))
            self._records = {}
            if self.manifest_path.exists():
                manifest = json.loads(self.manifest_path.read_text(encoding="utf-8"))
                index_path = self.directory / manifest["index_file"]
                metadata_path = self.directory / manifest["metadata_file"]
                if not index_path.is_file() or not metadata_path.is_file():
                    raise RuntimeError("RAG index files are incomplete; rebuild the shared index.")
                index = faiss.read_index(str(index_path))
                payload = json.loads(metadata_path.read_text(encoding="utf-8"))
                if payload.get("dimension") != self.dimension or index.d != self.dimension:
                    raise RuntimeError("Stored RAG index dimension does not match this service.")
                if payload.get("embedding_model") != AI_EMBEDDING_MODEL:
                    raise RuntimeError("Stored RAG index uses a different embedding model; rebuild it.")
                records = {int(key): value for key, value in payload["records"].items()}
                if index.ntotal != len(records):
                    raise RuntimeError("Stored RAG index and metadata counts do not match.")
                self._index = index
                self._records = records
            self._loaded = True
            self._manifest_mtime_ns = manifest_mtime_ns

    def replace_all(
        self,
        chunks: list[dict[str, Any]],
        vectors: np.ndarray,
        model_name: str,
    ) -> None:
        if vectors.shape != (len(chunks), self.dimension):
            raise ValueError("Chunk count and embedding matrix dimensions do not match.")
        ids = [int(chunk["vector_id"]) for chunk in chunks]
        if len(ids) != len(set(ids)):
            raise ValueError("Vector IDs must be unique.")
        with self._lock:
            new_index = faiss.IndexIDMap2(faiss.IndexFlatIP(self.dimension))
            new_records = {int(chunk["vector_id"]): chunk for chunk in chunks}
            if ids:
                new_index.add_with_ids(
                    np.ascontiguousarray(vectors, dtype=np.float32),
                    np.asarray(ids, dtype=np.int64),
                )
            self.directory.mkdir(parents=True, exist_ok=True)
            self._persist_pair(new_index, new_records, model_name)
            self._index, self._records = new_index, new_records
            self._loaded = True
            self._manifest_mtime_ns = self.manifest_path.stat().st_mtime_ns

    def search(self, query_vector: np.ndarray, limit: int) -> list[dict[str, Any]]:
        self.load()
        vector = np.ascontiguousarray(query_vector.reshape(1, -1), dtype=np.float32)
        if vector.shape[1] != self.dimension:
            raise ValueError("Query embedding dimension does not match the FAISS index.")
        with self._lock:
            if self._index.ntotal == 0:
                return []
            scores, ids = self._index.search(vector, min(limit, int(self._index.ntotal)))
            results = []
            for score, vector_id in zip(scores[0], ids[0], strict=True):
                record = self._records.get(int(vector_id))
                if record is not None and vector_id >= 0:
                    results.append({**record, "score": float(score)})
            return results

    def count(self) -> int:
        self.load()
        with self._lock:
            return int(self._index.ntotal)

    def _persist_pair(
        self,
        index: Any,
        records: dict[int, dict[str, Any]],
        model_name: str,
    ) -> None:
        self.directory.mkdir(parents=True, exist_ok=True)
        generation = uuid.uuid4().hex
        index_tmp = self._temporary_path(".faiss")
        metadata_tmp = self._temporary_path(".json")
        manifest_tmp = self._temporary_path(".manifest")
        index_path = self.directory / f"shared-{generation}.faiss"
        metadata_path = self.directory / f"shared-{generation}.json"
        try:
            faiss.write_index(index, str(index_tmp))
            payload = {
                "version": 1,
                "dimension": self.dimension,
                "embedding_model": model_name,
                "records": {str(key): value for key, value in records.items()},
            }
            metadata_tmp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
            os.replace(index_tmp, index_path)
            os.replace(metadata_tmp, metadata_path)
            manifest_tmp.write_text(
                json.dumps({"index_file": index_path.name, "metadata_file": metadata_path.name}),
                encoding="utf-8",
            )
            os.replace(manifest_tmp, self.manifest_path)
        finally:
            index_tmp.unlink(missing_ok=True)
            metadata_tmp.unlink(missing_ok=True)
            manifest_tmp.unlink(missing_ok=True)

    def _temporary_path(self, suffix: str) -> Path:
        handle, path = tempfile.mkstemp(prefix="rag-", suffix=suffix, dir=self.directory)
        os.close(handle)
        return Path(path)
