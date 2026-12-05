"""Repository operations for RAG knowledge documents and FAISS vector metadata.

Note:
    SQLite stores document and chunk metadata only. FAISS vector files are
    maintained separately on disk; deleting SQLite metadata requires
    coordinated external vector cleanup/re-indexing in Phase 5.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.ai.rag.models import KnowledgeChunk, KnowledgeDocument
from app.db.exceptions import (
    DuplicateRecordError,
    InvalidDataError,
    OwnershipViolationError,
    RecordNotFoundError,
    normalize_pagination,
)
from app.modules.auth.repository import require_user_by_id
from app.services.database_service import translate_integrity_error

SHARED_NAMESPACE = "shared"
VALID_DOCUMENT_STATUSES = frozenset({"pending", "processing", "indexed", "failed"})


def user_namespace(user_id: int) -> str:
    """Return the canonical FAISS namespace for a user's private documents."""
    return f"user_{user_id}"


def validate_namespace_ownership(document: KnowledgeDocument, index_namespace: str) -> None:
    """Ensure ``index_namespace`` matches the ownership scope of ``document``."""
    clean_ns = index_namespace.strip()
    if not clean_ns:
        raise InvalidDataError("index_namespace cannot be empty.")

    if document.user_id is None:
        if clean_ns != SHARED_NAMESPACE and not clean_ns.startswith(f"{SHARED_NAMESPACE}:"):
            raise OwnershipViolationError(
                "Shared documents must use a shared FAISS namespace."
            )
    else:
        expected = user_namespace(document.user_id)
        if clean_ns != expected and not clean_ns.startswith(f"{expected}:"):
            raise OwnershipViolationError(
                "Private documents must use the owning user's isolated FAISS namespace."
            )


def _require_modifiable_document(
    db: Session,
    document_id: int,
    *,
    user_id: int | None = None,
    trusted_internal: bool = False,
) -> KnowledgeDocument:
    doc = db.get(KnowledgeDocument, document_id)
    if doc is None:
        raise RecordNotFoundError("Knowledge document not found.")
    if doc.user_id is None:
        if not trusted_internal:
            raise OwnershipViolationError(
                "Shared knowledge documents can only be modified by trusted internal operations."
            )
    elif not trusted_internal and doc.user_id != user_id:
        raise RecordNotFoundError("Knowledge document not found.")
    return doc


def create_knowledge_document(
    db: Session,
    *,
    title: str,
    user_id: int | None = None,
    source: str | None = None,
    source_type: str | None = None,
    content_hash: str | None = None,
    status: str = "pending",
    trusted_internal: bool = False,
) -> KnowledgeDocument:
    """Create metadata for a shared (trusted internal) or private knowledge document."""
    if user_id is None and not trusted_internal:
        raise OwnershipViolationError(
            "Shared knowledge documents require trusted internal privileges."
        )
    if user_id is not None:
        require_user_by_id(db, user_id)

    clean_title = title.strip()
    if not clean_title:
        raise InvalidDataError("Knowledge document title cannot be empty.")
    if status not in VALID_DOCUMENT_STATUSES:
        raise InvalidDataError(f"Invalid document status: {status}")
    if status == "indexed":
        raise InvalidDataError(
            "New documents cannot be marked 'indexed' before external FAISS indexing completes."
        )

    doc = KnowledgeDocument(
        user_id=user_id,
        title=clean_title,
        source=source,
        source_type=source_type,
        content_hash=content_hash,
        status=status,
    )
    db.add(doc)
    try:
        db.flush()
    except IntegrityError as exc:
        raise translate_integrity_error(exc) from exc
    return doc


def get_authorized_document(
    db: Session,
    document_id: int,
    *,
    user_id: int | None = None,
) -> KnowledgeDocument | None:
    """Retrieve a document only if it is shared or owned by ``user_id``."""
    stmt = select(KnowledgeDocument).where(KnowledgeDocument.id == document_id)
    if user_id is None:
        stmt = stmt.where(KnowledgeDocument.user_id.is_(None))
    else:
        stmt = stmt.where(
            or_(KnowledgeDocument.user_id.is_(None), KnowledgeDocument.user_id == user_id)
        )
    return db.scalars(stmt).first()


def list_shared_documents(
    db: Session,
    *,
    status: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> list[KnowledgeDocument]:
    """List shared fashion knowledge documents (``user_id IS NULL``)."""
    bounded_limit, bounded_offset = normalize_pagination(limit, offset)
    stmt = select(KnowledgeDocument).where(KnowledgeDocument.user_id.is_(None))
    if status is not None:
        if status not in VALID_DOCUMENT_STATUSES:
            raise InvalidDataError(f"Invalid document status: {status}")
        stmt = stmt.where(KnowledgeDocument.status == status)
    stmt = (
        stmt.order_by(KnowledgeDocument.created_at.desc(), KnowledgeDocument.id.desc())
        .limit(bounded_limit)
        .offset(bounded_offset)
    )
    return list(db.scalars(stmt).all())


def list_user_documents(
    db: Session,
    user_id: int,
    *,
    status: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> list[KnowledgeDocument]:
    """List private knowledge documents owned by ``user_id``."""
    bounded_limit, bounded_offset = normalize_pagination(limit, offset)
    stmt = select(KnowledgeDocument).where(KnowledgeDocument.user_id == user_id)
    if status is not None:
        if status not in VALID_DOCUMENT_STATUSES:
            raise InvalidDataError(f"Invalid document status: {status}")
        stmt = stmt.where(KnowledgeDocument.status == status)
    stmt = (
        stmt.order_by(KnowledgeDocument.created_at.desc(), KnowledgeDocument.id.desc())
        .limit(bounded_limit)
        .offset(bounded_offset)
    )
    return list(db.scalars(stmt).all())


def update_document_status(
    db: Session,
    document_id: int,
    status: str,
    *,
    user_id: int | None = None,
    trusted_internal: bool = False,
    external_indexing_succeeded: bool = False,
) -> KnowledgeDocument:
    """Update a document's indexing lifecycle status.

    Setting status to ``'indexed'`` requires ``external_indexing_succeeded=True``
    so metadata never claims a document is indexed without an actual FAISS build.
    """
    if status not in VALID_DOCUMENT_STATUSES:
        raise InvalidDataError(f"Invalid document status: {status}")
    if status == "indexed" and not external_indexing_succeeded:
        raise InvalidDataError(
            "Document cannot be marked 'indexed' unless external FAISS indexing succeeded."
        )

    doc = _require_modifiable_document(
        db,
        document_id,
        user_id=user_id,
        trusted_internal=trusted_internal,
    )
    doc.status = status
    db.flush()
    return doc


def create_document_chunks(
    db: Session,
    document_id: int,
    chunks: list[dict[str, Any]],
    *,
    user_id: int | None = None,
    trusted_internal: bool = False,
) -> list[KnowledgeChunk]:
    """Create metadata chunks for an authorized document with namespace validation."""
    doc = _require_modifiable_document(
        db,
        document_id,
        user_id=user_id,
        trusted_internal=trusted_internal,
    )

    created: list[KnowledgeChunk] = []
    for entry in chunks:
        chunk_index = int(entry["chunk_index"])
        if chunk_index < 0:
            raise InvalidDataError("chunk_index must be nonnegative.")

        vector_id = entry.get("vector_id")
        if vector_id is not None and int(vector_id) < 0:
            raise InvalidDataError("vector_id must be nonnegative when provided.")

        ns = str(
            entry.get(
                "index_namespace",
                SHARED_NAMESPACE if doc.user_id is None else user_namespace(doc.user_id),
            )
        )
        validate_namespace_ownership(doc, ns)

        chunk_text = str(entry.get("chunk_text", "")).strip()
        if not chunk_text:
            raise InvalidDataError("chunk_text cannot be empty.")

        chunk = KnowledgeChunk(
            document_id=doc.id,
            chunk_index=chunk_index,
            vector_id=int(vector_id) if vector_id is not None else None,
            index_namespace=ns.strip(),
            chunk_text=chunk_text,
            embedding_model=entry.get("embedding_model"),
        )
        db.add(chunk)
        created.append(chunk)

    try:
        db.flush()
    except IntegrityError as exc:
        raise translate_integrity_error(exc) from exc
    return created


def list_document_chunks(
    db: Session,
    document_id: int,
    *,
    user_id: int | None = None,
    limit: int = 100,
    offset: int = 0,
) -> list[KnowledgeChunk]:
    """List chunks for an authorized document ordered by ``chunk_index``."""
    doc = get_authorized_document(db, document_id, user_id=user_id)
    if doc is None:
        raise RecordNotFoundError("Knowledge document not found.")

    bounded_limit, bounded_offset = normalize_pagination(limit, offset)
    stmt = (
        select(KnowledgeChunk)
        .where(KnowledgeChunk.document_id == doc.id)
        .order_by(KnowledgeChunk.chunk_index.asc(), KnowledgeChunk.id.asc())
        .limit(bounded_limit)
        .offset(bounded_offset)
    )
    return list(db.scalars(stmt).all())


def associate_chunk_vector_id(
    db: Session,
    chunk_id: int,
    vector_id: int,
    *,
    user_id: int | None = None,
    trusted_internal: bool = False,
) -> KnowledgeChunk:
    """Associate a FAISS ``vector_id`` with an existing authorized chunk."""
    if vector_id < 0:
        raise InvalidDataError("vector_id must be nonnegative.")

    chunk = db.get(KnowledgeChunk, chunk_id)
    if chunk is None:
        raise RecordNotFoundError("Knowledge chunk not found.")

    _require_modifiable_document(
        db,
        chunk.document_id,
        user_id=user_id,
        trusted_internal=trusted_internal,
    )

    conflict = db.scalars(
        select(KnowledgeChunk).where(
            KnowledgeChunk.index_namespace == chunk.index_namespace,
            KnowledgeChunk.vector_id == vector_id,
            KnowledgeChunk.id != chunk.id,
        )
    ).first()
    if conflict is not None:
        raise DuplicateRecordError(
            "vector_id is already assigned within this index_namespace."
        )

    chunk.vector_id = vector_id
    try:
        db.flush()
    except IntegrityError as exc:
        raise translate_integrity_error(exc) from exc
    return chunk


def get_authorized_chunk_by_vector(
    db: Session,
    *,
    index_namespace: str,
    vector_id: int,
    user_id: int | None = None,
) -> KnowledgeChunk | None:
    """Retrieve a chunk by ``(index_namespace, vector_id)`` enforcing namespace ownership."""
    clean_ns = index_namespace.strip()
    if clean_ns.startswith("user_"):
        if user_id is None:
            raise OwnershipViolationError("Authentication is required for private RAG namespaces.")
        expected = user_namespace(user_id)
        if clean_ns != expected and not clean_ns.startswith(f"{expected}:"):
            raise OwnershipViolationError("Cross-user RAG namespace access is forbidden.")

    stmt = (
        select(KnowledgeChunk)
        .join(KnowledgeDocument, KnowledgeDocument.id == KnowledgeChunk.document_id)
        .where(
            KnowledgeChunk.index_namespace == clean_ns,
            KnowledgeChunk.vector_id == vector_id,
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
    return db.scalars(stmt).first()


def delete_knowledge_document(
    db: Session,
    document_id: int,
    *,
    user_id: int | None = None,
    trusted_internal: bool = False,
) -> bool:
    """Delete a knowledge document and cascade to its SQLite chunk metadata.

    Note:
        External FAISS vector cleanup/rebuild must be coordinated separately.
    """
    doc = _require_modifiable_document(
        db,
        document_id,
        user_id=user_id,
        trusted_internal=trusted_internal,
    )
    db.delete(doc)
    db.flush()
    return True
