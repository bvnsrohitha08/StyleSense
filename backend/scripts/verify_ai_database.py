"""AI, RAG, and vector-mapping database verification script (temporary DB)."""

from __future__ import annotations

from datetime import date, datetime, timezone
import json
from pathlib import Path
import tempfile

from alembic import command
from alembic.config import Config
from sqlalchemy import select, text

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
from app.ai.services.context_builder import (
    build_ai_user_context,
    get_feedback_for_ai,
    get_wardrobe_for_ai,
)
from app.ai.services.recommendation_persistence import (
    get_authorized_chat_history,
    persist_ai_outfit_recommendation,
    persist_assistant_reply,
    persist_user_message,
    start_assistant_conversation,
)
from app.config import BACKEND_DIR
from app.database import create_db_engine, create_session_factory
from app.db.exceptions import OwnershipViolationError
from app.modules.auth.repository import create_user
from app.modules.calendar.repository import create_calendar_event
from app.modules.closet.repository import create_clothing_item, deactivate_clothing_item
from app.modules.recommendations.models import Outfit
from app.modules.recommendations.repository import upsert_outfit_feedback
from app.services.database_service import transaction_scope


def _record(results: list[bool], label: str, passed: bool, detail: str) -> None:
    status = "PASS" if passed else "FAIL"
    print(f"[{status}] {label}: {detail}")
    results.append(passed)


def run_ai_database_verification() -> int:
    """Verify all Phase 5 AI/RAG database contracts on an isolated temp database."""
    results: list[bool] = []
    faiss_ready = is_faiss_available()
    print(
        f"[INFO] Real FAISS availability: {'AVAILABLE' if faiss_ready else 'UNAVAILABLE (Python 3.14.5 / faiss-cpu & numpy not installed; using test-only InMemoryTestVectorIndex for contract checks)'}"
    )

    with tempfile.TemporaryDirectory() as tmp_dir:
        temp_db = Path(tmp_dir) / "verify_ai.db"
        alembic_cfg = Config(str(BACKEND_DIR / "alembic.ini"))
        alembic_cfg.set_main_option("sqlalchemy.url", f"sqlite:///{temp_db.as_posix()}")
        command.upgrade(alembic_cfg, "head")

        engine = create_db_engine(f"sqlite:///{temp_db.as_posix()}", enable_wal=False)
        session_factory = create_session_factory(engine)
        db = session_factory()

        try:
            with transaction_scope(db):
                alice = create_user(
                    db,
                    name="Alice AI",
                    email="alice.ai@example.com",
                    password_hash="secret_hash_a",
                    is_active=True,
                )
                bob = create_user(
                    db,
                    name="Bob AI",
                    email="bob.ai@example.com",
                    password_hash="secret_hash_b",
                    is_active=True,
                )
                a_top = create_clothing_item(
                    db,
                    alice.id,
                    name="Ivory Linen Shirt",
                    category="top",
                    color="ivory",
                    fabric="linen",
                    tags=["work", "breathable"],
                    image_url="private://cloudinary/alice/shirt",
                )
                a_bottom = create_clothing_item(
                    db,
                    alice.id,
                    name="Olive Trousers",
                    category="bottom",
                    color="olive",
                    fabric="cotton",
                    tags=["work"],
                )
                a_inactive = create_clothing_item(
                    db,
                    alice.id,
                    name="Retired Hoodie",
                    category="outerwear",
                )
                deactivate_clothing_item(db, alice.id, a_inactive.id)
                b_top = create_clothing_item(
                    db,
                    bob.id,
                    name="Bob Secret Blazer",
                    category="outerwear",
                )

            # 1 & 2. AI user context & sensitive info exclusion
            ctx = build_ai_user_context(db, alice.id, occasion="work")
            ctx_json = json.dumps(ctx)
            _record(
                results,
                "1. AI user context retrieval",
                ctx["wardrobe_summary"]["active_item_count"] == 2
                and ctx.get("request_context", {}).get("occasion") == "work",
                f"active_items={ctx['wardrobe_summary']['active_item_count']}",
            )
            _record(
                results,
                "2. Sensitive information exclusion",
                "secret_hash_a" not in ctx_json
                and "alice.ai@example.com" not in ctx_json
                and "private://cloudinary/" not in ctx_json
                and "Bob" not in ctx_json,
                "password_hash, email, private image URLs, and other users excluded",
            )

            # 3. Wardrobe retrieval
            wardrobe = get_wardrobe_for_ai(db, alice.id, tags=["work"])
            _record(
                results,
                "3. Wardrobe retrieval",
                len(wardrobe) == 2 and all(w["is_active"] for w in wardrobe),
                f"matched_items={len(wardrobe)}",
            )

            # 4 & 5. Knowledge document lifecycle + chunks
            with transaction_scope(db):
                shared_doc, created_new = register_knowledge_document(
                    db,
                    title="Linen Care Guide",
                    raw_content="Linen keeps cool in humid climates.",
                    source="knowledge/fabric_guides.json",
                    trusted_internal=True,
                )
                priv_doc, _ = register_knowledge_document(
                    db,
                    title="Alice Notes",
                    user_id=alice.id,
                    raw_content="Alice prefers olive tones.",
                )
                pending_doc, _ = register_knowledge_document(
                    db,
                    title="Bob Unindexed Notes",
                    user_id=bob.id,
                    raw_content="Bob secret unindexed text.",
                )
                prepare_document_chunks(
                    db,
                    shared_doc.id,
                    ["Linen keeps cool in humid climates."],
                    embedding_model="test-embed-v1",
                    trusted_internal=True,
                )
                prepare_document_chunks(
                    db,
                    priv_doc.id,
                    ["Alice prefers olive tones."],
                    user_id=alice.id,
                    embedding_model="test-embed-v1",
                )
                prepare_document_chunks(
                    db,
                    pending_doc.id,
                    ["Bob secret unindexed text."],
                    user_id=bob.id,
                    embedding_model="test-embed-v1",
                )

            _record(
                results,
                "4. Knowledge document lifecycle",
                created_new and shared_doc.status == "pending",
                f"shared_doc_id={shared_doc.id}, status={shared_doc.status}",
            )

            # 6, 7, 8, 9. Vector mapping, shared/private access, stale vectors (test adapter)
            test_index = InMemoryTestVectorIndex(dimension=4)

            def _fake_embed(texts: list[str]) -> list[list[float]]:
                return [[1.0, 0.0, 0.0, 0.0] for _ in texts]

            synchronize_document_with_index(
                db,
                shared_doc.id,
                embed_fn=_fake_embed,
                vector_index=test_index,
                embedding_model="test-embed-v1",
                trusted_internal=True,
            )
            synchronize_document_with_index(
                db,
                priv_doc.id,
                embed_fn=_fake_embed,
                vector_index=test_index,
                embedding_model="test-embed-v1",
                user_id=alice.id,
            )

            _record(
                results,
                "5. Knowledge chunk persistence",
                shared_doc.status == "indexed" and priv_doc.status == "indexed",
                "chunks persisted with valid vector_id mappings",
            )

            resolved_all = search_authorized_knowledge(
                db,
                vector_index=test_index,
                user_id=alice.id,
                query_embedding=[1.0, 0.0, 0.0, 0.0],
                top_k=5,
                expected_embedding_model="test-embed-v1",
            )
            _record(
                results,
                "6. Vector mapping resolution (test adapter)",
                len(resolved_all) == 2,
                f"resolved_chunks={len(resolved_all)}",
            )
            _record(
                results,
                "7. Shared knowledge access",
                any(r.is_shared and r.document_id == shared_doc.id for r in resolved_all),
                "shared document accessible to Alice",
            )

            bob_cannot_read_alice_ns = False
            try:
                resolve_vector_results(
                    db,
                    user_id=bob.id,
                    index_namespace=user_namespace(alice.id),
                    hits=[VectorSearchHit(vector_id=2, score=0.99, namespace=user_namespace(alice.id))],
                )
            except OwnershipViolationError:
                bob_cannot_read_alice_ns = True
            _record(
                results,
                "8. Private knowledge isolation",
                bob_cannot_read_alice_ns,
                "Bob blocked from Alice's private namespace",
            )

            stale_only = resolve_vector_results(
                db,
                user_id=alice.id,
                index_namespace=SHARED_NAMESPACE,
                hits=[VectorSearchHit(vector_id=999999, score=0.95, namespace=SHARED_NAMESPACE)],
            )
            _record(
                results,
                "9. Stale vector handling",
                stale_only == [],
                "stale/missing vector_id safely ignored",
            )

            # 10, 11, 12, 13. Recommendation validation, persistence, cross-user rejection, rollback
            outfit = persist_ai_outfit_recommendation(
                db,
                alice.id,
                name="AI Work Capsule",
                occasion="work",
                clothing_item_ids=[a_top.id, a_bottom.id],
                styling_explanation="Ivory linen shirt balanced with olive trousers.",
                is_saved=False,
            )
            _record(
                results,
                "10. Recommendation validation",
                outfit.id > 0 and outfit.is_saved is False,
                f"outfit_id={outfit.id}",
            )
            _record(
                results,
                "11. Recommendation persistence",
                len(outfit.outfit_items) == 2,
                f"outfit_items={len(outfit.outfit_items)}",
            )

            cross_rejected = False
            pre_count = len(db.scalars(select(Outfit).where(Outfit.user_id == alice.id)).all())
            try:
                persist_ai_outfit_recommendation(
                    db,
                    alice.id,
                    name="Cross User Fail",
                    occasion="work",
                    clothing_item_ids=[a_top.id, b_top.id],
                    styling_explanation="Invalid cross-user pairing.",
                )
            except OwnershipViolationError:
                cross_rejected = True
            post_count = len(db.scalars(select(Outfit).where(Outfit.user_id == alice.id)).all())
            _record(
                results,
                "12. Cross-user recommendation rejection",
                cross_rejected,
                "cross-user clothing ID rejected",
            )
            _record(
                results,
                "13. Transaction rollback",
                pre_count == post_count == 1,
                "failed recommendation rolled back with zero partial outfits",
            )

            # 14. Conversation history retrieval
            conv = start_assistant_conversation(db, alice.id, title="AI Stylist")
            persist_user_message(db, alice.id, conv.id, content="What goes with olive?")
            persist_assistant_reply(db, alice.id, conv.id, content="Try ivory linen.")
            history = get_authorized_chat_history(db, alice.id, conv.id, limit=10)
            _record(
                results,
                "14. Conversation history retrieval",
                len(history) == 2 and [h["role"] for h in history] == ["user", "assistant"],
                f"messages={len(history)}",
            )

            # 15. Feedback retrieval
            with transaction_scope(db):
                upsert_outfit_feedback(
                    db,
                    alice.id,
                    outfit.id,
                    rating=5,
                    comments="Super breathable!",
                )
            fb_list = get_feedback_for_ai(db, alice.id, occasion="work")
            _record(
                results,
                "15. Feedback retrieval",
                len(fb_list) == 1 and fb_list[0]["rating"] == 5 and len(fb_list[0]["clothing_characteristics"]) == 2,
                f"feedback_count={len(fb_list)}",
            )

            # 16. Database integrity
            with engine.connect() as conn:
                fk_violations = conn.execute(text("PRAGMA foreign_key_check")).fetchall()
                integrity = str(conn.execute(text("PRAGMA integrity_check")).scalar_one()).lower()
            _record(
                results,
                "16. Database integrity",
                len(fk_violations) == 0 and integrity == "ok",
                f"fk_violations={len(fk_violations)}, integrity={integrity}",
            )
        finally:
            db.close()
            engine.dispose()

    print(f"\nSummary: {sum(results)}/{len(results)} AI database checks passed.")
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(run_ai_database_verification())
