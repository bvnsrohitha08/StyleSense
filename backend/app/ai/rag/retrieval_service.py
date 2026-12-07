"""Authorized vector result resolution and RAG retrieval against SQLite metadata."""

from __future__ import annotations

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.ai.rag.contracts import (
    ResolvedChunkResult,
    VectorIndexProtocol,
    VectorSearchHit,
)
from app.ai.rag.models import KnowledgeChunk, KnowledgeDocument
from app.ai.rag.repository import SHARED_NAMESPACE, user_namespace
from app.db.exceptions import InvalidDataError, OwnershipViolationError


def _sanitize_source(source: str | None) -> str | None:
    """Return logical source identifier without leaking local filesystem paths."""
    if not source:
        return None
    clean = source.strip()
    if not clean:
        return None
    if ":" in clean[:4] or clean.startswith("/") or "\\" in clean:
        # Reduce OS-like paths to their basename or logical relative suffix
        parts = clean.replace("\\", "/").split("/")
        return "/".join(parts[-2:]) if len(parts) >= 2 else parts[-1]
    return clean


def _assert_namespace_authorized(index_namespace: str, user_id: int | None) -> str:
    clean_ns = index_namespace.strip()
    if not clean_ns:
        raise InvalidDataError("index_namespace cannot be empty.")

    if clean_ns == SHARED_NAMESPACE or clean_ns.startswith(f"{SHARED_NAMESPACE}:"):
        return clean_ns

    if clean_ns.startswith("user_"):
        if user_id is None:
            raise OwnershipViolationError(
                "Authentication is required to query private RAG namespaces."
            )
        expected = user_namespace(user_id)
        if clean_ns != expected and not clean_ns.startswith(f"{expected}:"):
            raise OwnershipViolationError(
                "Cross-user RAG namespace access is forbidden."
            )
        return clean_ns

    raise OwnershipViolationError("Unrecognized or unauthorized RAG namespace.")


def resolve_vector_results(
    db: Session,
    *,
    user_id: int | None,
    index_namespace: str,
    hits: list[VectorSearchHit],
    expected_embedding_model: str | None = None,
) -> list[ResolvedChunkResult]:
    """Resolve vector search hits against authorized, indexed SQLite metadata.

    Ignores stale/missing vector IDs, unindexed (pending/processing/failed)
    documents, and embedding-model mismatches while strictly enforcing SQLite
    document ownership.
    """
    clean_ns = _assert_namespace_authorized(index_namespace, user_id)
    if not hits:
        return []

    vector_ids = [hit.vector_id for hit in hits if hit.vector_id >= 0]
    if not vector_ids:
        return []

    stmt = (
        select(KnowledgeChunk)
        .options(joinedload(KnowledgeChunk.document))
        .join(KnowledgeDocument, KnowledgeDocument.id == KnowledgeChunk.document_id)
        .where(
            KnowledgeChunk.index_namespace == clean_ns,
            KnowledgeChunk.vector_id.in_(vector_ids),
            KnowledgeDocument.status == "indexed",
        )
    )
    if user_id is None:
        stmt = stmt.where(KnowledgeDocument.user_id.is_(None))
    else:
        stmt = stmt.where(
            or_(
                KnowledgeDocument.user_id.is_(None),
                KnowledgeDocument.user_id == user_id,
            )
        )

    chunks = list(db.scalars(stmt).all())
    chunks_by_vid = {
        chunk.vector_id: chunk for chunk in chunks if chunk.vector_id is not None
    }

    is_shared_ns = clean_ns == SHARED_NAMESPACE or clean_ns.startswith(f"{SHARED_NAMESPACE}:")
    resolved: list[ResolvedChunkResult] = []
    seen_chunk_ids: set[int] = set()

    for hit in hits:
        chunk = chunks_by_vid.get(hit.vector_id)
        if chunk is None or chunk.id in seen_chunk_ids:
            continue

        doc = chunk.document
        if doc is None or doc.status != "indexed":
            continue

        # Double-check namespace vs SQLite ownership agreement
        if is_shared_ns and doc.user_id is not None:
            continue
        if (not is_shared_ns) and doc.user_id != user_id:
            continue

        if (
            expected_embedding_model is not None
            and chunk.embedding_model is not None
            and chunk.embedding_model != expected_embedding_model
        ):
            continue

        seen_chunk_ids.add(chunk.id)
        resolved.append(
            ResolvedChunkResult(
                document_id=doc.id,
                document_title=doc.title,
                document_source=_sanitize_source(doc.source),
                chunk_id=chunk.id,
                chunk_index=chunk.chunk_index,
                chunk_text=chunk.chunk_text,
                index_namespace=chunk.index_namespace,
                vector_id=hit.vector_id,
                score=hit.score,
                embedding_model=chunk.embedding_model,
                is_shared=doc.user_id is None,
            )
        )

    return resolved


def search_authorized_knowledge(
    db: Session,
    *,
    vector_index: VectorIndexProtocol,
    user_id: int | None,
    query_embedding: list[float],
    include_shared: bool = True,
    include_private: bool = True,
    top_k: int = 5,
    expected_embedding_model: str | None = None,
) -> list[ResolvedChunkResult]:
    """Search authorized shared and private namespaces and resolve against SQLite."""
    if top_k < 1:
        raise InvalidDataError("top_k must be at least 1.")
    if not vector_index.is_available():
        raise InvalidDataError("Vector index is unavailable.")

    namespaces: list[str] = []
    if include_shared:
        namespaces.append(SHARED_NAMESPACE)
    if include_private and user_id is not None:
        namespaces.append(user_namespace(user_id))

    all_results: list[ResolvedChunkResult] = []
    for ns in namespaces:
        hits = vector_index.search(ns, query_embedding, top_k=top_k)
        resolved = resolve_vector_results(
            db,
            user_id=user_id,
            index_namespace=ns,
            hits=hits,
            expected_embedding_model=expected_embedding_model,
        )
        all_results.extend(resolved)

    all_results.sort(key=lambda item: (-item.score, item.document_id, item.chunk_index))
    return all_results[:top_k]
