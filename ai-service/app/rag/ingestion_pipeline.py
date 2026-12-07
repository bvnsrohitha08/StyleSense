"""Prepare and atomically replace the local shared fashion knowledge index."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Iterable

from app.config import (
    AI_EMBEDDING_MODEL,
    AI_EMBEDDING_DIMENSION,
    RAG_CHUNK_OVERLAP,
    RAG_CHUNK_SIZE,
    RAG_INDEX_DIR,
)
from app.embeddings.text_embeddings import embed_passages
from app.rag.document_loader import SourceDocument, load_documents
from app.rag.text_splitter import split_text
from app.rag.vector_store import FaissVectorStore


@dataclass(frozen=True, slots=True)
class IngestionResult:
    document_count: int
    chunk_count: int
    embedding_model: str


class RAGPipeline:
    def __init__(self) -> None:
        self.store = FaissVectorStore(
            RAG_INDEX_DIR,
            dimension=AI_EMBEDDING_DIMENSION,
        )

    def ensure_index(self) -> None:
        self.store.load()
        if self.store.count() == 0:
            documents = load_documents()
            if documents:
                self.ingest(documents)

    def ingest(self, documents: Iterable[SourceDocument]) -> IngestionResult:
        entries: list[dict[str, object]] = []
        doc_ids: set[str] = set()
        for document in documents:
            title = document.title.strip()
            source = document.source.strip()
            content = document.content.strip()
            if not title or not source or not content:
                raise ValueError("Every knowledge document needs title, source, and content.")
            doc_id = hashlib.sha256(f"{source}\0{title}".encode("utf-8")).hexdigest()[:24]
            if doc_id in doc_ids:
                raise ValueError(f"Duplicate knowledge document: {title}")
            doc_ids.add(doc_id)
            for chunk_index, chunk in enumerate(
                split_text(content, chunk_size=RAG_CHUNK_SIZE, overlap=RAG_CHUNK_OVERLAP)
            ):
                vector_id = int(
                    hashlib.sha256(f"{doc_id}:{chunk_index}".encode("utf-8")).hexdigest()[:15],
                    16,
                )
                entries.append({
                    "vector_id": vector_id,
                    "document_id": doc_id,
                    "chunk_index": chunk_index,
                    "title": title,
                    "source": source,
                    "text": chunk,
                    "source_title": document.source_title,
                    "publisher": document.publisher,
                    "source_license": document.source_license,
                    "license_url": document.license_url,
                    "accessed_at": document.accessed_at,
                    "provenance_type": document.provenance_type,
                    "source_metadata": document.source_metadata,
                })
        vectors = embed_passages([str(entry["text"]) for entry in entries])
        self.store.replace_all(entries, vectors, AI_EMBEDDING_MODEL)
        return IngestionResult(len(doc_ids), len(entries), AI_EMBEDDING_MODEL)

    def retrieve(self, query: str, *, limit: int | None = None) -> list[dict[str, object]]:
        from app.config import RAG_TOP_K
        from app.rag.retriever import FashionRetriever

        self.ensure_index()
        if self.store.count() == 0:
            return []
        return FashionRetriever(self.store).retrieve(query, limit=limit or RAG_TOP_K)


_pipeline: RAGPipeline | None = None


def get_rag_pipeline() -> RAGPipeline:
    global _pipeline
    if _pipeline is None:
        _pipeline = RAGPipeline()
    return _pipeline
