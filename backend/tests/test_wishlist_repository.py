"""Regression tests for wishlist/shopping repository normalization, constraints, and migration."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from alembic import command
from alembic.config import Config
import pytest
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session, sessionmaker

from app.config import BACKEND_DIR
from app.database import create_db_engine
from app.db.exceptions import DuplicateRecordError, InvalidDataError, RecordNotFoundError
from app.modules.auth.repository import create_user
from app.modules.preferences.models import Brand
from app.modules.shopping.models import WishlistItem
from app.modules.shopping.repository import (
    MAX_WISHLIST_NOTES_LENGTH,
    add_to_wishlist,
    delete_wishlist_item,
    get_wishlist_item,
    list_wishlist,
    list_wishlist_items,
    require_wishlist_item,
    update_wishlist_item,
    upsert_product,
)
from app.services.database_service import transaction_scope


def _seed_users_and_products(session: Session) -> dict[str, object]:
    with transaction_scope(session):
        alice = create_user(
            session,
            name="Alice Wishlist",
            email="alice_wishlist@example.com",
            password_hash="synthetic_hash_a",
        )
        bob = create_user(
            session,
            name="Bob Wishlist",
            email="bob_wishlist@example.com",
            password_hash="synthetic_hash_b",
        )
        brand = Brand(name="TestLinenCo")
        session.add(brand)
        session.flush()

        p_active_1 = upsert_product(
            session,
            name="Linen Shirt",
            category="top",
            product_url="https://example.com/wishlist/linen-shirt",
            brand_id=brand.id,
            price=199900,
            currency="INR",
            is_active=True,
        )
        p_active_2 = upsert_product(
            session,
            name="Chino Trousers",
            category="bottom",
            product_url="https://example.com/wishlist/chino-trousers",
            brand_id=brand.id,
            price=249900,
            currency="INR",
            is_active=True,
        )
        p_inactive = upsert_product(
            session,
            name="Archived Sweater",
            category="top",
            product_url="https://example.com/wishlist/archived-sweater",
            brand_id=brand.id,
            price=299900,
            currency="INR",
            is_active=False,
        )
    return {
        "alice": alice,
        "bob": bob,
        "p1": p_active_1,
        "p2": p_active_2,
        "p_inactive": p_inactive,
    }


def test_add_to_wishlist_defaults_and_legacy_caller_compatibility(schema_session: Session) -> None:
    """Three-argument add_to_wishlist(db, user_id, product_id) sets notes=None and status='pending'."""
    seeded = _seed_users_and_products(schema_session)
    alice = seeded["alice"]
    p1 = seeded["p1"]

    with transaction_scope(schema_session):
        item = add_to_wishlist(schema_session, alice.id, p1.id)

    assert item.user_id == alice.id
    assert item.product_id == p1.id
    assert item.notes is None
    assert item.status == "pending"
    assert item.created_at is not None
    assert item.updated_at is not None
    legacy_products = list_wishlist(schema_session, alice.id)
    assert [p.id for p in legacy_products] == [p1.id]


def test_add_to_wishlist_normalizes_notes_and_status(schema_session: Session) -> None:
    """Valid notes and mixed-case statuses are trimmed/normalized; whitespace-only notes become None."""
    seeded = _seed_users_and_products(schema_session)
    alice = seeded["alice"]
    p1 = seeded["p1"]
    p2 = seeded["p2"]

    with transaction_scope(schema_session):
        item1 = add_to_wishlist(
            schema_session,
            alice.id,
            p1.id,
            notes="  Need size M for summer travel  ",
            status="  PURCHASED ",
        )
        item2 = add_to_wishlist(
            schema_session,
            alice.id,
            p2.id,
            notes="   ",
        )

    assert item1.notes == "Need size M for summer travel"
    assert item1.status == "purchased"
    assert item2.notes is None
    assert item2.status == "pending"


def test_add_and_update_wishlist_rejects_invalid_notes_and_status(schema_session: Session) -> None:
    """Excessive notes and invalid statuses are rejected with InvalidDataError."""
    seeded = _seed_users_and_products(schema_session)
    alice = seeded["alice"]
    p1 = seeded["p1"]

    with pytest.raises(InvalidDataError):
        add_to_wishlist(
            schema_session,
            alice.id,
            p1.id,
            notes="a" * (MAX_WISHLIST_NOTES_LENGTH + 1),
        )

    with pytest.raises(InvalidDataError):
        add_to_wishlist(schema_session, alice.id, p1.id, status="archived")

    with pytest.raises(InvalidDataError):
        add_to_wishlist(schema_session, alice.id, p1.id, status="   ")

    with transaction_scope(schema_session):
        add_to_wishlist(schema_session, alice.id, p1.id, notes="Initial note")

    with pytest.raises(InvalidDataError):
        update_wishlist_item(schema_session, alice.id, p1.id, status="cancelled")

    with pytest.raises(InvalidDataError):
        update_wishlist_item(
            schema_session,
            alice.id,
            p1.id,
            notes="b" * (MAX_WISHLIST_NOTES_LENGTH + 1),
        )


def test_wishlist_updates_status_notes_and_updated_at(schema_session: Session) -> None:
    """Valid updates transition status/notes cleanly and advance updated_at."""
    seeded = _seed_users_and_products(schema_session)
    alice = seeded["alice"]
    p1 = seeded["p1"]

    with transaction_scope(schema_session):
        created = add_to_wishlist(schema_session, alice.id, p1.id, notes="Compare fabric")
        earlier = datetime(2025, 1, 1, 0, 0, tzinfo=timezone.utc)
        created.updated_at = earlier
        schema_session.flush()

    with transaction_scope(schema_session):
        updated = update_wishlist_item(
            schema_session,
            alice.id,
            p1.id,
            notes="  Ordered medium  ",
            status="purchased",
        )

    assert updated.notes == "Ordered medium"
    assert updated.status == "purchased"
    assert updated.updated_at > earlier

    with transaction_scope(schema_session):
        cleared = update_wishlist_item(
            schema_session,
            alice.id,
            p1.id,
            clear_notes=True,
            status="pending",
        )
    assert cleared.notes is None
    assert cleared.status == "pending"


def test_wishlist_duplicates_missing_inactive_and_ownership_isolation(schema_session: Session) -> None:
    """Enforces duplicate rejection, nonexistent/inactive rejection, and strict user isolation."""
    seeded = _seed_users_and_products(schema_session)
    alice = seeded["alice"]
    bob = seeded["bob"]
    p1 = seeded["p1"]
    p_inactive = seeded["p_inactive"]

    with pytest.raises(RecordNotFoundError):
        add_to_wishlist(schema_session, alice.id, 999999)

    with pytest.raises(RecordNotFoundError):
        add_to_wishlist(schema_session, alice.id, p_inactive.id)

    with pytest.raises(RecordNotFoundError):
        add_to_wishlist(schema_session, 999999, p1.id)

    with transaction_scope(schema_session):
        add_to_wishlist(schema_session, alice.id, p1.id, notes="Alice private note")

    with pytest.raises(DuplicateRecordError):
        add_to_wishlist(schema_session, alice.id, p1.id)

    assert get_wishlist_item(schema_session, bob.id, p1.id) is None
    assert list_wishlist_items(schema_session, bob.id) == []
    with pytest.raises(RecordNotFoundError):
        require_wishlist_item(schema_session, bob.id, p1.id)
    with pytest.raises(RecordNotFoundError):
        update_wishlist_item(schema_session, bob.id, p1.id, status="purchased")
    with pytest.raises(RecordNotFoundError):
        delete_wishlist_item(schema_session, bob.id, p1.id)

    with transaction_scope(schema_session):
        assert delete_wishlist_item(schema_session, alice.id, p1.id) is True
    assert get_wishlist_item(schema_session, alice.id, p1.id) is None


def test_wishlist_transaction_rollback(test_session_factory: sessionmaker[Session]) -> None:
    """Exceptions inside transaction_scope roll back wishlist inserts completely."""
    setup_db = test_session_factory()
    # Build schema on the underlying engine via Alembic or metadata before rollback check
    from app.db.base import Base

    Base.metadata.create_all(bind=setup_db.get_bind())
    seeded = _seed_users_and_products(setup_db)
    alice = seeded["alice"]
    p1 = seeded["p1"]
    setup_db.close()

    session = test_session_factory()
    try:
        with pytest.raises(RuntimeError, match="forced failure"):
            with transaction_scope(session):
                add_to_wishlist(session, alice.id, p1.id, notes="Should roll back")
                raise RuntimeError("forced failure")
        assert session.get(WishlistItem, (alice.id, p1.id)) is None
    finally:
        session.close()


def test_migration_35fafb09b3c0_preserves_existing_wishlist_rows(tmp_path: Path) -> None:
    """Upgrading from 92a5935b16e0 to 35fafb09b3c0 preserves rows, defaults, and constraints."""
    temp_db = tmp_path / "wishlist_migration.db"
    alembic_cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    alembic_cfg.set_main_option("sqlalchemy.url", f"sqlite:///{temp_db.as_posix()}")

    command.upgrade(alembic_cfg, "92a5935b16e0")
    engine = create_db_engine(f"sqlite:///{temp_db.as_posix()}", enable_wal=False)
    try:
        with engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO users (id, name, email, password_hash, is_active) "
                    "VALUES (1, 'MigUser', 'mig@example.com', 'hash', 1)"
                )
            )
            conn.execute(
                text(
                    "INSERT INTO products (id, name, category, currency, product_url, is_active) "
                    "VALUES (1, 'MigProd', 'top', 'INR', 'https://example.com/mig-1', 1)"
                )
            )
            conn.execute(text("INSERT INTO wishlist_items (user_id, product_id) VALUES (1, 1)"))
    finally:
        engine.dispose()

    command.upgrade(alembic_cfg, "35fafb09b3c0")
    engine = create_db_engine(f"sqlite:///{temp_db.as_posix()}", enable_wal=False)
    try:
        inspector = inspect(engine)
        cols = {c["name"]: c for c in inspector.get_columns("wishlist_items")}
        assert set(cols.keys()) == {"user_id", "product_id", "notes", "status", "created_at", "updated_at"}
        assert cols["notes"]["nullable"] is True
        assert cols["status"]["nullable"] is False
        assert cols["updated_at"]["nullable"] is False
        assert inspector.get_pk_constraint("wishlist_items")["constrained_columns"] == ["user_id", "product_id"]
        fk_targets = {fk["referred_table"] for fk in inspector.get_foreign_keys("wishlist_items")}
        assert fk_targets == {"users", "products"}
        check_names = {ck["name"] for ck in inspector.get_check_constraints("wishlist_items")}
        assert "ck_wishlist_items_status_valid" in check_names

        with engine.connect() as conn:
            row = conn.execute(
                text("SELECT user_id, product_id, notes, status, updated_at FROM wishlist_items WHERE user_id = 1")
            ).mappings().one()
            assert row["product_id"] == 1
            assert row["notes"] is None
            assert row["status"] == "pending"
            assert row["updated_at"] is not None
    finally:
        engine.dispose()

    command.downgrade(alembic_cfg, "92a5935b16e0")
    command.upgrade(alembic_cfg, "35fafb09b3c0")
    engine = create_db_engine(f"sqlite:///{temp_db.as_posix()}", enable_wal=False)
    try:
        cols_after = {c["name"] for c in inspect(engine).get_columns("wishlist_items")}
        assert {"notes", "status", "updated_at"}.issubset(cols_after)
    finally:
        engine.dispose()
