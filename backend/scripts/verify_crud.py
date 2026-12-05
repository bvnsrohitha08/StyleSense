"""Non-destructive CRUD verification against a temporary Alembic-migrated SQLite DB."""

from __future__ import annotations

from datetime import date, datetime, timezone
from pathlib import Path
import tempfile

from alembic import command
from alembic.config import Config
from sqlalchemy import text

import app.db.model_registry  # noqa: F401
from app.ai.rag.repository import (
    SHARED_NAMESPACE,
    associate_chunk_vector_id,
    create_document_chunks,
    create_knowledge_document,
    get_authorized_chunk_by_vector,
    list_document_chunks,
    update_document_status,
    user_namespace,
)
from app.config import BACKEND_DIR
from app.database import create_db_engine, create_session_factory
from app.db.exceptions import (
    DuplicateRecordError,
    InvalidDataError,
    OwnershipViolationError,
    RecordNotFoundError,
)
from app.modules.assistant.repository import (
    add_message,
    create_conversation,
    get_conversation,
    list_conversation_messages,
)
from app.modules.auth.repository import create_user, get_user_for_authentication, update_user_profile
from app.modules.calendar.repository import (
    create_calendar_event,
    get_calendar_event,
    list_events_in_range,
)
from app.modules.closet.repository import (
    create_clothing_item,
    deactivate_clothing_item,
    list_clothing_items,
)
from app.modules.preferences.repository import (
    add_user_brand,
    list_brands,
    update_budget_range,
    upsert_preferences,
)
from app.modules.recommendations.repository import (
    create_outfit,
    get_outfit,
    upsert_outfit_feedback,
)
from app.modules.shopping.repository import add_to_wishlist, list_products, list_wishlist
from app.modules.style_dna.repository import (
    add_user_aesthetic,
    create_body_analysis,
    get_style_dna,
    list_aesthetics,
    upsert_style_dna,
)
from app.services.database_service import transaction_scope
from app.services.user_context_service import get_user_context
from scripts.seed_database import seed_catalog


def _record(results: list[bool], label: str, passed: bool, detail: str) -> None:
    status = "PASS" if passed else "FAIL"
    print(f"[{status}] {label}: {detail}")
    results.append(passed)


def run_crud_verification() -> int:
    """Execute end-to-end CRUD verification in an isolated temporary directory."""
    results: list[bool] = []

    with tempfile.TemporaryDirectory() as tmp_dir:
        temp_db = Path(tmp_dir) / "verify_crud.db"
        alembic_cfg = Config(str(BACKEND_DIR / "alembic.ini"))
        alembic_cfg.set_main_option("sqlalchemy.url", f"sqlite:///{temp_db.as_posix()}")
        command.upgrade(alembic_cfg, "head")

        engine = create_db_engine(f"sqlite:///{temp_db.as_posix()}", enable_wal=False)
        session_factory = create_session_factory(engine)
        db = session_factory()

        try:
            with transaction_scope(db):
                seed_counts: dict[str, dict[str, int]] = {
                    "aesthetics": {"created": 0, "skipped": 0, "updated": 0},
                    "brands": {"created": 0, "skipped": 0, "updated": 0},
                    "products": {"created": 0, "skipped": 0, "updated": 0},
                }
                seed_catalog(db, seed_counts)
                alice = create_user(
                    db,
                    name="Alice Verify",
                    email="Alice.Verify@example.com",
                    password_hash="hashed_pw_a",
                )
                bob = create_user(
                    db,
                    name="Bob Verify",
                    email="bob.verify@example.com",
                    password_hash="hashed_pw_b",
                )
                update_user_profile(db, alice.id, name="Alice Verified")
                looked_up = get_user_for_authentication(db, "alice.verify@example.com")
            _record(
                results,
                "User creation and lookup",
                looked_up is not None and looked_up.name == "Alice Verified",
                f"user_id={alice.id}",
            )

            with transaction_scope(db):
                upsert_style_dna(
                    db,
                    alice.id,
                    user_type="Minimalist",
                    preferred_colors=["ivory", "navy"],
                    style_description="Clean monochrome staples.",
                )
                aes_list = list_aesthetics(db, limit=5)
                add_user_aesthetic(db, alice.id, aes_list[0].id)
                create_body_analysis(
                    db,
                    alice.id,
                    analysis_description="Prefers structured shoulders",
                    user_confirmed=True,
                )
                dna = get_style_dna(db, alice.id)
            _record(
                results,
                "Style DNA creation and retrieval",
                dna is not None and dna.user_type == "Minimalist",
                f"colors={dna.preferred_colors if dna else None}",
            )

            with transaction_scope(db):
                brands = list_brands(db, limit=5)
                add_user_brand(db, alice.id, brands[0].id)
                upsert_preferences(
                    db,
                    alice.id,
                    preferred_fabrics=["linen"],
                    preferred_fit="relaxed",
                    comfort_preferences={"breathability": "high"},
                    budget_min=100000,
                    budget_max=300000,
                    currency="INR",
                )
                pref = update_budget_range(db, alice.id, budget_min=120000, budget_max=400000)
            _record(
                results,
                "Preference updates",
                pref.budget_min == 120000 and pref.budget_max == 400000,
                f"budget={pref.budget_min}..{pref.budget_max} {pref.currency}",
            )

            with transaction_scope(db):
                top = create_clothing_item(
                    db,
                    alice.id,
                    name="Linen Shirt",
                    category="top",
                    color="ivory",
                    fabric="linen",
                    brand_id=brands[0].id,
                )
                bottom = create_clothing_item(
                    db,
                    alice.id,
                    name="Navy Chinos",
                    category="bottom",
                    color="navy",
                    fabric="cotton",
                )
                retired = create_clothing_item(
                    db,
                    alice.id,
                    name="Old Tee",
                    category="top",
                    color="grey",
                )
                deactivate_clothing_item(db, alice.id, retired.id)
                filtered = list_clothing_items(db, alice.id, category="top", color="ivory")
            _record(
                results,
                "Wardrobe creation and filtering",
                len(filtered) == 1 and filtered[0].id == top.id,
                f"filtered_count={len(filtered)}",
            )

            with transaction_scope(db):
                outfit = create_outfit(
                    db,
                    alice.id,
                    name="Office Smart Casual",
                    occasion="work",
                    ai_reasoning="Breathable ivory linen balanced by navy chinos.",
                    is_saved=True,
                    clothing_item_ids=[top.id, bottom.id],
                )
                fetched_outfit = get_outfit(db, alice.id, outfit.id)
            _record(
                results,
                "Outfit creation with clothing associations",
                fetched_outfit is not None and len(fetched_outfit.outfit_items) == 2,
                f"outfit_id={outfit.id}, items=2",
            )

            with transaction_scope(db):
                fb = upsert_outfit_feedback(
                    db,
                    alice.id,
                    outfit.id,
                    rating=5,
                    comments="Comfortable all day.",
                )
            _record(results, "Outfit feedback", fb.rating == 5, f"rating={fb.rating}")

            with transaction_scope(db):
                conv = create_conversation(db, alice.id, title="Trip Packing")
                add_message(db, alice.id, conv.id, role="user", content="Pack for Goa?")
                add_message(db, alice.id, conv.id, role="assistant", content="Bring linen shirts.")
                msgs = list_conversation_messages(db, alice.id, conv.id)
            _record(
                results,
                "Conversation and message operations",
                len(msgs) == 2 and [m.role for m in msgs] == ["user", "assistant"],
                f"messages={len(msgs)}",
            )

            with transaction_scope(db):
                prods = list_products(db, category="top", min_price=50000, max_price=300000, currency="INR")
                add_to_wishlist(db, alice.id, prods[0].id)
                wishlist = list_wishlist(db, alice.id)
            _record(
                results,
                "Product and wishlist operations",
                len(prods) >= 1 and len(wishlist) == 1,
                f"wishlist_count={len(wishlist)}",
            )

            with transaction_scope(db):
                ev = create_calendar_event(
                    db,
                    alice.id,
                    outfit_id=outfit.id,
                    title="Board Review",
                    event_date=date(2026, 12, 16),
                    occasion="work",
                )
                found_ev = get_calendar_event(db, alice.id, ev.id)
                range_evs = list_events_in_range(
                    db, alice.id, date(2026, 12, 1), date(2026, 12, 31)
                )
            _record(
                results,
                "Calendar operations",
                found_ev is not None and len(range_evs) == 1,
                f"event_id={ev.id}",
            )

            with transaction_scope(db):
                doc = create_knowledge_document(
                    db,
                    user_id=alice.id,
                    title="Alice Style Guide",
                    source="notes.md",
                )
                chunks = create_document_chunks(
                    db,
                    doc.id,
                    [{"chunk_index": 0, "chunk_text": "Prefer linen in summer."}],
                    user_id=alice.id,
                )
                associate_chunk_vector_id(db, chunks[0].id, 7, user_id=alice.id)
                update_document_status(
                    db,
                    doc.id,
                    "indexed",
                    user_id=alice.id,
                    external_indexing_succeeded=True,
                )
                listed_chunks = list_document_chunks(db, doc.id, user_id=alice.id)
                by_vec = get_authorized_chunk_by_vector(
                    db,
                    index_namespace=user_namespace(alice.id),
                    vector_id=7,
                    user_id=alice.id,
                )
            _record(
                results,
                "RAG metadata operations",
                len(listed_chunks) == 1 and by_vec is not None and by_vec.vector_id == 7,
                f"doc_id={doc.id}, namespace={user_namespace(alice.id)}",
            )

            ctx = get_user_context(db, alice.id)
            ctx_ok = (
                "password_hash" not in ctx["user"]
                and ctx["wardrobe_summary"]["active_item_count"] == 2
                and len(ctx["saved_outfits"]) == 1
                and "body_proportion_preferences" not in ctx
            )
            _record(
                results,
                "User context retrieval",
                ctx_ok,
                f"active_items={ctx['wardrobe_summary']['active_item_count']}",
            )

            # Cross-user access rejection checks
            cross_conv_blocked = get_conversation(db, bob.id, conv.id) is None
            cross_cal_blocked = False
            try:
                create_calendar_event(
                    db,
                    bob.id,
                    outfit_id=outfit.id,
                    title="Bob Hijack",
                    event_date=date(2026, 12, 17),
                )
            except OwnershipViolationError:
                cross_cal_blocked = True
            cross_rag_blocked = False
            try:
                get_authorized_chunk_by_vector(
                    db,
                    index_namespace=user_namespace(alice.id),
                    vector_id=7,
                    user_id=bob.id,
                )
            except OwnershipViolationError:
                cross_rag_blocked = True
            _record(
                results,
                "Cross-user access rejection",
                cross_conv_blocked and cross_cal_blocked and cross_rag_blocked,
                "conversation, calendar, and RAG namespace isolated",
            )

            # Transaction rollback check
            rolled_back = False
            try:
                with transaction_scope(db):
                    create_clothing_item(
                        db,
                        bob.id,
                        name="Should Rollback",
                        category="top",
                    )
                    create_outfit(
                        db,
                        bob.id,
                        name="Bad Outfit",
                        clothing_item_ids=[top.id],  # Alice's item -> triggers rollback
                    )
            except OwnershipViolationError:
                rolled_back = True
            bob_items = list_clothing_items(db, bob.id)
            _record(
                results,
                "Transaction rollback",
                rolled_back and len(bob_items) == 0,
                "Atomic rollback preserved clean state",
            )

            with engine.connect() as conn:
                fk_violations = conn.execute(text("PRAGMA foreign_key_check")).fetchall()
                integrity = str(conn.execute(text("PRAGMA integrity_check")).scalar_one()).lower()
            _record(
                results,
                "Database integrity",
                len(fk_violations) == 0 and integrity == "ok",
                f"fk_violations={len(fk_violations)}, integrity={integrity}",
            )
        finally:
            db.close()
            engine.dispose()

    print(f"\nSummary: {sum(results)}/{len(results)} CRUD verification checks passed.")
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(run_crud_verification())
