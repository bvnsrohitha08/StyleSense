"""Tests for vector ID mapping, SQLite-FAISS sync, namespace isolation, and stale IDs.

Note:
    The tests using ``InMemoryTestVectorIndex`` verify the SQLite metadata and
    vector-resolution contracts using an explicit test-only adapter because
    ``faiss-cpu`` / ``numpy`` are not installed in Python 3.14.5.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy.orm import Session

from app.ai.rag.contracts import (
    InMemoryTestVectorIndex,
    VectorSearchHit,
    is_faiss_available,
)
from app.ai.rag.metadata_service import (
    prepare_document_chunks,
    register_knowledge_document,
    synchronize_document_with_index,
)
from app.ai.rag.repository import SHARED_NAMESPACE, user_namespace
from app.ai.rag.retrieval_service import resolve_vector_results, search_authorized_knowledge
from app.db.exceptions import OwnershipViolationError
from app.modules.auth.repository import create_user
from app.services.database_service import transaction_scope


def _embed_4d(texts: list[str]) -> list[list[float]]:
    out: list[list[float]] = []
    for idx, _ in enumerate(texts):
        vec = [0.0, 0.0, 0.0, 0.0]
        vec[idx % 4] = 1.0
        out.append(vec)
    return out


def test_fake_vector_index_sync_resolution_and_isolation(
    schema_session: Session,
    tmp_path: Path,
) -> None:
    """[Test-only InMemoryTestVectorIndex] Sync, shared/private retrieval, and isolation."""
    with transaction_scope(schema_session):
        alice = create_user(
            schema_session,
            name="Alice Vec",
            email="alice_vec@example.com",
            password_hash="hash_a",
        )
        bob = create_user(
            schema_session,
            name="Bob Vec",
            email="bob_vec@example.com",
            password_hash="hash_b",
        )
        shared_doc, _ = register_knowledge_document(
            schema_session,
            title="Shared Aesthetics",
            source=r"C:\secret\local\path\fashion_aesthetics.json",
            trusted_internal=True,
        )
        alice_doc, _ = register_knowledge_document(
            schema_session,
            title="Alice Private Doc",
            user_id=alice.id,
        )
        bob_unindexed_doc, _ = register_knowledge_document(
            schema_session,
            title="Bob Unindexed Doc",
            user_id=bob.id,
        )
        prepare_document_chunks(
            schema_session,
            shared_doc.id,
            ["Minimalist palettes use neutral tones."],
            trusted_internal=True,
        )
        prepare_document_chunks(
            schema_session,
            alice_doc.id,
            ["Alice prefers olive linen shirts."],
            user_id=alice.id,
        )
        prepare_document_chunks(
            schema_session,
            bob_unindexed_doc.id,
            ["Bob pending text should never be retrieved."],
            user_id=bob.id,
        )

    fake_index = InMemoryTestVectorIndex(dimension=4, storage_dir=tmp_path / "vec_store")
    synchronize_document_with_index(
        schema_session,
        shared_doc.id,
        embed_fn=_embed_4d,
        vector_index=fake_index,
        embedding_model="test-embed-v1",
        trusted_internal=True,
    )
    synchronize_document_with_index(
        schema_session,
        alice_doc.id,
        embed_fn=_embed_4d,
        vector_index=fake_index,
        embedding_model="test-embed-v1",
        user_id=alice.id,
    )

    # Unindexed doc remains pending & excluded even if a vector ID existed in index
    alice_results = search_authorized_knowledge(
        schema_session,
        vector_index=fake_index,
        user_id=alice.id,
        query_embedding=[1.0, 0.0, 0.0, 0.0],
        top_k=5,
        expected_embedding_model="test-embed-v1",
    )
    assert len(alice_results) == 2
    assert {r.document_id for r in alice_results} == {shared_doc.id, alice_doc.id}
    # Local OS path prefix stripped in sanitized source
    shared_res = next(r for r in alice_results if r.is_shared)
    assert shared_res.document_source == "path/fashion_aesthetics.json"

    # Bob can see shared knowledge, but NEVER Alice's private namespace
    bob_results = search_authorized_knowledge(
        schema_session,
        vector_index=fake_index,
        user_id=bob.id,
        query_embedding=[1.0, 0.0, 0.0, 0.0],
        top_k=5,
    )
    assert [r.document_id for r in bob_results] == [shared_doc.id]

    with pytest.raises(OwnershipViolationError):
        resolve_vector_results(
            schema_session,
            user_id=bob.id,
            index_namespace=user_namespace(alice.id),
            hits=[VectorSearchHit(vector_id=2, score=1.0, namespace=user_namespace(alice.id))],
        )

    # Stale vector IDs and missing chunks are safely ignored
    stale = resolve_vector_results(
        schema_session,
        user_id=alice.id,
        index_namespace=SHARED_NAMESPACE,
        hits=[VectorSearchHit(vector_id=99999, score=0.9, namespace=SHARED_NAMESPACE)],
    )
    assert stale == []


def test_fake_vector_index_sync_failure_handling(schema_session: Session) -> None:
    """[Test-only InMemoryTestVectorIndex] Sync failure marks failed and rolls back vectors."""
    with transaction_scope(schema_session):
        user = create_user(
            schema_session,
            name="Fail Sync",
            email="failsync@example.com",
            password_hash="hash_fs",
        )
        doc, _ = register_knowledge_document(
            schema_session,
            title="Fail Doc",
            user_id=user.id,
        )
        chunks = prepare_document_chunks(
            schema_session,
            doc.id,
            ["Chunk 1"],
            user_id=user.id,
        )
        chunk_id = chunks[0].id

    broken_index = InMemoryTestVectorIndex(dimension=4, fail_on_persist=True)
    with pytest.raises(RuntimeError, match="persistence failure"):
        synchronize_document_with_index(
            schema_session,
            doc.id,
            embed_fn=_embed_4d,
            vector_index=broken_index,
            embedding_model="test-embed-v1",
            user_id=user.id,
        )

    schema_session.expire_all()
    assert doc.status == "failed"
    assert broken_index.search(user_namespace(user.id), [1.0, 0.0, 0.0, 0.0]) == []
    # Chunk vector_id remained unset
    from app.ai.rag.models import KnowledgeChunk

    chunk_row = schema_session.get(KnowledgeChunk, chunk_id)
    assert chunk_row is not None and chunk_row.vector_id is None


@pytest.mark.skipif(
    not is_faiss_available(),
    reason="Real FAISS/NumPy not installed in Python 3.14.5 environment.",
)
def test_real_faiss_temporary_index_integration(tmp_path: Path) -> None:
    """Conditional real-FAISS integration check when faiss + numpy are installed."""
    import faiss  # type: ignore[import-not-found]
    import numpy as np  # type: ignore[import-not-found]

    index = faiss.IndexIDMap(faiss.IndexFlatIP(4))
    vecs = np.array([[1.0, 0.0, 0.0, 0.0]], dtype="float32")
    ids = np.array([1], dtype="int64")
    index.add_with_ids(vecs, ids)
    _scores, found = index.search(vecs, 1)
    assert int(found[0][0]) == 1
