"""Tests for scripts/seed_database.py safety, counts, and idempotency."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.ai.rag.models import KnowledgeChunk, KnowledgeDocument
from app.modules.assistant.models import Conversation, Message
from app.modules.auth.models import User
from app.modules.auth.repository import create_user
from app.modules.calendar.models import CalendarEvent
from app.modules.closet.models import ClothingItem
from app.modules.preferences.models import Brand, Preference, UserBrand
from app.modules.recommendations.models import Outfit, OutfitFeedback, OutfitItem
from app.modules.shopping.models import Product, WishlistItem
from app.modules.style_dna.models import Aesthetic, StyleDNA, UserAesthetic
from app.services.database_service import transaction_scope
from scripts.seed_database import run_seed


def _count(db: Session, model: type[object]) -> int:
    return int(db.scalar(select(func.count()).select_from(model)) or 0)


def test_seed_catalog_and_demo_idempotency(
    schema_engine: Engine,
    test_session_factory: sessionmaker[Session],
) -> None:
    """Catalog and demo seeding create exact expected counts and are idempotent on rerun."""
    # Pre-create a non-demo user that must be preserved untouched
    setup_db = test_session_factory()
    try:
        with transaction_scope(setup_db):
            create_user(
                setup_db,
                name="Existing Real User",
                email="existing@example.com",
                password_hash="existing_hash",
                is_active=True,
            )
    finally:
        setup_db.close()

    code1, counts1 = run_seed(
        demo=False,
        session_factory=test_session_factory,
        app_env="development",
        is_local_sqlite=True,
    )
    assert code1 == 0
    assert counts1["aesthetics"]["created"] == 12
    assert counts1["brands"]["created"] == 10
    assert counts1["products"]["created"] == 20

    code2, counts2 = run_seed(
        demo=True,
        session_factory=test_session_factory,
        app_env="development",
        is_local_sqlite=True,
    )
    assert code2 == 0
    assert counts2["aesthetics"]["created"] == 0
    assert counts2["aesthetics"]["skipped"] == 12
    assert counts2["users"]["created"] == 2
    assert counts2["clothing_items"]["created"] == 20
    assert counts2["outfits"]["created"] == 6

    # Rerun demo seeding: zero new records created across every table
    code3, counts3 = run_seed(
        demo=True,
        session_factory=test_session_factory,
        app_env="development",
        is_local_sqlite=True,
    )
    assert code3 == 0
    assert all(stats["created"] == 0 for stats in counts3.values())

    verify_db = test_session_factory()
    try:
        assert _count(verify_db, Aesthetic) == 12
        assert _count(verify_db, Brand) == 10
        assert _count(verify_db, Product) == 20
        assert _count(verify_db, User) == 3  # 1 existing + 2 demo
        assert _count(verify_db, StyleDNA) == 2
        assert _count(verify_db, Preference) == 2
        assert _count(verify_db, UserAesthetic) == 6
        assert _count(verify_db, UserBrand) == 6
        assert _count(verify_db, ClothingItem) == 20
        assert _count(verify_db, Outfit) == 6
        assert _count(verify_db, OutfitItem) >= 6
        assert _count(verify_db, OutfitFeedback) == 4
        assert _count(verify_db, Conversation) == 2
        assert _count(verify_db, Message) == 8
        assert _count(verify_db, WishlistItem) == 6
        assert _count(verify_db, CalendarEvent) == 6
        assert _count(verify_db, KnowledgeDocument) == 5
        assert _count(verify_db, KnowledgeChunk) == 5

        # Demo users are inactive with unusable hashes and RAG chunks have no fake vector IDs
        demo_users = list(
            verify_db.scalars(select(User).where(User.email.in_(["maya.demo@example.com", "arjun.demo@example.com"]))).all()
        )
        assert len(demo_users) == 2
        assert all(u.is_active is False for u in demo_users)

        docs = list(verify_db.scalars(select(KnowledgeDocument)).all())
        assert all(d.status == "pending" for d in docs)
        chunks = list(verify_db.scalars(select(KnowledgeChunk)).all())
        assert all(c.vector_id is None for c in chunks)
    finally:
        verify_db.close()


def test_seed_refuses_production_and_nonlocal_demo(
    test_session_factory: sessionmaker[Session],
) -> None:
    """Seed script refuses production environments and non-local demo targets."""
    prod_code, _ = run_seed(
        demo=False,
        session_factory=test_session_factory,
        app_env="production",
        is_local_sqlite=True,
    )
    assert prod_code != 0

    nonlocal_demo_code, _ = run_seed(
        demo=True,
        session_factory=test_session_factory,
        app_env="development",
        is_local_sqlite=False,
    )
    assert nonlocal_demo_code != 0
