"""Knowledge document lifecycle and SQLite-to-vector synchronization service."""

from __future__ import annotations

from collections.abc import Callable
import hashlib
import logging

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.ai.rag.contracts import VectorIndexProtocol
from app.ai.rag.models import KnowledgeChunk, KnowledgeDocument
from app.ai.rag.repository import (
    SHARED_NAMESPACE,
    associate_chunk_vector_id,
    create_document_chunks,
    create_knowledge_document,
    delete_knowledge_document,
    get_authorized_document,
    update_document_status,
    user_namespace,
)
from app.db.exceptions import InvalidDataError, OwnershipViolationError, RecordNotFoundError
from app.services.database_service import transaction_scope

logger = logging.getLogger(__name__)


def compute_content_hash(content: str) -> str:
    """Return a deterministic SHA-256 hex digest for document deduplication."""
    return hashlib.sha256(content.strip().encode("utf-8")).hexdigest()


def register_knowledge_document(
    db: Session,
    *,
    title: str,
    user_id: int | None = None,
    source: str | None = None,
    source_type: str | None = None,
    raw_content: str | None = None,
    content_hash: str | None = None,
    trusted_internal: bool = False,
    deduplicate: bool = True,
) -> tuple[KnowledgeDocument, bool]:
    """Register a pending knowledge document, optionally deduplicating by ``content_hash``.

    Returns ``(document, created_new)``.
    """
    effective_hash = content_hash
    if effective_hash is None and raw_content is not None and raw_content.strip():
        effective_hash = compute_content_hash(raw_content)

    if deduplicate and effective_hash:
        stmt = select(KnowledgeDocument).where(KnowledgeDocument.content_hash == effective_hash)
        if user_id is None:
            if not trusted_internal:
                raise OwnershipViolationError(
                    "Shared knowledge documents require trusted internal privileges."
                )
            stmt = stmt.where(KnowledgeDocument.user_id.is_(None))
        else:
            stmt = stmt.where(KnowledgeDocument.user_id == user_id)
        existing = db.scalars(stmt).first()
        if existing is not None:
            return existing, False

    doc = create_knowledge_document(
        db,
        title=title,
        user_id=user_id,
        source=source,
        source_type=source_type,
        content_hash=effective_hash,
        status="pending",
        trusted_internal=trusted_internal,
    )
    return doc, True


def prepare_document_chunks(
    db: Session,
    document_id: int,
    chunk_texts: list[str],
    *,
    user_id: int | None = None,
    index_namespace: str | None = None,
    embedding_model: str | None = None,
    trusted_internal: bool = False,
    replace_existing: bool = False,
) -> list[KnowledgeChunk]:
    """Create ordered ``KnowledgeChunk`` metadata rows (``vector_id=None``)."""
    if not chunk_texts:
        raise InvalidDataError("At least one non-empty chunk is required.")

    doc = get_authorized_document(db, document_id, user_id=user_id)
    if doc is None:
        raise RecordNotFoundError("Knowledge document not found.")
    if doc.user_id is None and not trusted_internal:
        raise OwnershipViolationError(
            "Shared knowledge documents require trusted internal privileges."
        )

    target_ns = index_namespace or (
        SHARED_NAMESPACE if doc.user_id is None else user_namespace(doc.user_id)
    )

    if replace_existing:
        db.execute(delete(KnowledgeChunk).where(KnowledgeChunk.document_id == doc.id))
        db.flush()

    payload = [
        {
            "chunk_index": idx,
            "chunk_text": text_val,
            "index_namespace": target_ns,
            "embedding_model": embedding_model,
            "vector_id": None,
        }
        for idx, text_val in enumerate(chunk_texts)
    ]
    return create_document_chunks(
        db,
        doc.id,
        payload,
        user_id=user_id,
        trusted_internal=trusted_internal,
    )


def start_document_indexing(
    db: Session,
    document_id: int,
    *,
    user_id: int | None = None,
    trusted_internal: bool = False,
) -> KnowledgeDocument:
    """Transition a ``pending`` or ``failed`` document into ``processing``."""
    doc = get_authorized_document(db, document_id, user_id=user_id)
    if doc is None:
        raise RecordNotFoundError("Knowledge document not found.")
    if doc.status not in {"pending", "failed"}:
        raise InvalidDataError(
            f"Cannot start indexing from status '{doc.status}'."
        )
    return update_document_status(
        db,
        document_id,
        "processing",
        user_id=user_id,
        trusted_internal=trusted_internal,
    )


def mark_document_failed(
    db: Session,
    document_id: int,
    *,
    user_id: int | None = None,
    trusted_internal: bool = False,
) -> KnowledgeDocument:
    """Record a failed indexing attempt on a knowledge document."""
    return update_document_status(
        db,
        document_id,
        "failed",
        user_id=user_id,
        trusted_internal=trusted_internal,
    )


def retry_failed_document(
    db: Session,
    document_id: int,
    *,
    user_id: int | None = None,
    trusted_internal: bool = False,
) -> KnowledgeDocument:
    """Reset a ``failed`` document to ``pending`` and clear stale vector IDs."""
    doc = get_authorized_document(db, document_id, user_id=user_id)
    if doc is None:
        raise RecordNotFoundError("Knowledge document not found.")
    if doc.status != "failed":
        raise InvalidDataError("Only failed documents can be retried.")

    chunks = list(
        db.scalars(
            select(KnowledgeChunk).where(KnowledgeChunk.document_id == doc.id)
        ).all()
    )
    for chunk in chunks:
        chunk.vector_id = None

    return update_document_status(
        db,
        document_id,
        "pending",
        user_id=user_id,
        trusted_internal=trusted_internal,
    )


def synchronize_document_with_index(
    db: Session,
    document_id: int,
    *,
    embed_fn: Callable[[list[str]], list[list[float]]],
    vector_index: VectorIndexProtocol,
    embedding_model: str,
    user_id: int | None = None,
    trusted_internal: bool = False,
) -> KnowledgeDocument:
    """Execute recoverable SQLite + vector index synchronization.

    Avoids holding SQLite write locks during slow embedding generation or
    external vector persistence, and removes inserted vectors if final SQLite
    mapping persistence fails.
    """
    if not vector_index.is_available():
        raise InvalidDataError("Vector index is unavailable.")

    with transaction_scope(db):
        doc = start_document_indexing(
            db,
            document_id,
            user_id=user_id,
            trusted_internal=trusted_internal,
        )
        chunks = list(
            db.scalars(
                select(KnowledgeChunk)
                .where(KnowledgeChunk.document_id == doc.id)
                .order_by(KnowledgeChunk.chunk_index.asc())
            ).all()
        )
        if not chunks:
            raise InvalidDataError("Cannot index a document with zero chunks.")
        namespace = chunks[0].index_namespace
        chunk_ids = [chunk.id for chunk in chunks]
        chunk_texts = [chunk.chunk_text for chunk in chunks]
        # Deterministic vector IDs derived from SQLite chunk primary keys
        vector_ids = list(chunk_ids)

    vectors_added = False
    try:
        embeddings = embed_fn(chunk_texts)
        if len(embeddings) != len(chunk_ids):
            raise InvalidDataError("Embedding count does not match chunk count.")
        vector_index.add_vectors(namespace, vector_ids, embeddings)
        vectors_added = True
        vector_index.persist(namespace)
    except Exception:
        if vectors_added:
            try:
                vector_index.remove_vectors(namespace, vector_ids)
                vector_index.persist(namespace)
            except Exception as cleanup_exc:
                logger.warning(
                    "Compensating vector cleanup failed for doc %s: %s",
                    document_id,
                    type(cleanup_exc).__name__,
                )
        with transaction_scope(db):
            mark_document_failed(
                db,
                document_id,
                user_id=user_id,
                trusted_internal=trusted_internal,
            )
        raise

    try:
        with transaction_scope(db):
            for chunk_id, vec_id in zip(chunk_ids, vector_ids, strict=True):
                chunk = associate_chunk_vector_id(
                    db,
                    chunk_id,
                    vec_id,
                    user_id=user_id,
                    trusted_internal=trusted_internal,
                )
                chunk.embedding_model = embedding_model
            indexed_doc = update_document_status(
                db,
                document_id,
                "indexed",
                user_id=user_id,
                trusted_internal=trusted_internal,
                external_indexing_succeeded=True,
            )
        return indexed_doc
    except Exception:
        try:
            vector_index.remove_vectors(namespace, vector_ids)
            vector_index.persist(namespace)
        except Exception as cleanup_exc:
            logger.warning(
                "Compensating vector rollback failed for doc %s: %s",
                document_id,
                type(cleanup_exc).__name__,
            )
        with transaction_scope(db):
            mark_document_failed(
                db,
                document_id,
                user_id=user_id,
                trusted_internal=trusted_internal,
            )
        raise


def delete_document_and_vectors(
    db: Session,
    document_id: int,
    *,
    vector_index: VectorIndexProtocol | None = None,
    user_id: int | None = None,
    trusted_internal: bool = False,
) -> bool:
    """Delete SQLite document metadata and remove associated external vectors."""
    chunks = list(
        db.scalars(
            select(KnowledgeChunk).where(KnowledgeChunk.document_id == document_id)
        ).all()
    )
    by_namespace: dict[str, list[int]] = {}
    for chunk in chunks:
        if chunk.vector_id is not None:
            by_namespace.setdefault(chunk.index_namespace, []).append(chunk.vector_id)

    deleted = delete_knowledge_document(
        db,
        document_id,
        user_id=user_id,
        trusted_internal=trusted_internal,
    )
    db.commit()

    if deleted and vector_index is not None and by_namespace:
        for ns, vec_ids in by_namespace.items():
            try:
                vector_index.remove_vectors(ns, vec_ids)
                vector_index.persist(ns)
            except Exception as exc:
                logger.warning(
                    "External vector cleanup failed for namespace %s: %s",
                    ns,
                    type(exc).__name__,
                )
    return deleted
