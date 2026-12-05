"""Tests for knowledge document lifecycle, deduplication, and chunk management."""

from __future__ import annotations

import pytest
from sqlalchemy.orm import Session

from app.ai.rag.metadata_service import (
    compute_content_hash,
    delete_document_and_vectors,
    mark_document_failed,
    prepare_document_chunks,
    register_knowledge_document,
    retry_failed_document,
    start_document_indexing,
)
from app.ai.rag.repository import list_document_chunks, list_shared_documents, list_user_documents
from app.db.exceptions import InvalidDataError, OwnershipViolationError
from app.modules.auth.repository import create_user
from app.services.database_service import transaction_scope


def test_knowledge_document_lifecycle_and_deduplication(schema_session: Session) -> None:
    """Documents transition pending -> processing -> failed -> pending and deduplicate by hash."""
    with transaction_scope(schema_session):
        user = create_user(
            schema_session,
            name="DocOwner",
            email="docowner@example.com",
            password_hash="hash_do",
        )
        doc, created1 = register_knowledge_document(
            schema_session,
            title="Wardrobe Guide",
            user_id=user.id,
            raw_content="Prefer breathable cotton and linen.",
        )
        dup_doc, created2 = register_knowledge_document(
            schema_session,
            title="Wardrobe Guide Copy",
            user_id=user.id,
            raw_content="Prefer breathable cotton and linen.",
        )

    assert created1 is True
    assert created2 is False
    assert dup_doc.id == doc.id
    assert doc.content_hash == compute_content_hash("Prefer breathable cotton and linen.")
    assert doc.status == "pending"

    with transaction_scope(schema_session):
        chunks = prepare_document_chunks(
            schema_session,
            doc.id,
            ["Chunk A", "Chunk B"],
            user_id=user.id,
            embedding_model="test-embed-v1",
        )
        assert [c.chunk_index for c in chunks] == [0, 1]
        assert all(c.vector_id is None for c in chunks)

        start_document_indexing(schema_session, doc.id, user_id=user.id)
        assert doc.status == "processing"
        mark_document_failed(schema_session, doc.id, user_id=user.id)
        assert doc.status == "failed"
        retry_failed_document(schema_session, doc.id, user_id=user.id)
        assert doc.status == "pending"

    assert len(list_document_chunks(schema_session, doc.id, user_id=user.id)) == 2
    assert len(list_user_documents(schema_session, user.id)) == 1


def test_shared_knowledge_restrictions_and_safe_deletion(schema_session: Session) -> None:
    """Shared knowledge writes require trusted internal access; deletion cascades chunks."""
    with pytest.raises(OwnershipViolationError):
        register_knowledge_document(
            schema_session,
            title="Untrusted Shared",
            user_id=None,
            trusted_internal=False,
        )

    with transaction_scope(schema_session):
        shared, _ = register_knowledge_document(
            schema_session,
            title="Trusted Shared",
            user_id=None,
            raw_content="Shared fashion knowledge.",
            trusted_internal=True,
        )
        prepare_document_chunks(
            schema_session,
            shared.id,
            ["Shared fashion knowledge."],
            trusted_internal=True,
        )

    assert len(list_shared_documents(schema_session)) == 1
    with pytest.raises(InvalidDataError):
        prepare_document_chunks(schema_session, shared.id, [], trusted_internal=True)

    assert delete_document_and_vectors(schema_session, shared.id, trusted_internal=True) is True
    assert list_shared_documents(schema_session) == []
