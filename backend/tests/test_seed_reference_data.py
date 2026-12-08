"""Targeted tests for production-safe reference-data seeding and startup prep."""

from __future__ import annotations

from sqlalchemy import func, or_, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.modules.auth.models import User
from app.modules.auth.repository import create_user
from app.modules.preferences.models import Brand
from app.modules.shopping.models import Product, WishlistItem
from app.modules.shopping.repository import add_to_wishlist
from app.modules.style_dna.models import Aesthetic
from app.services.database_service import transaction_scope
from scripts.seed_reference_data import run_reference_seed


def _count(db: Session, model: type[object]) -> int:
    return int(db.scalar(select(func.count()).select_from(model)) or 0)


def test_production_reference_seed_is_idempotent_and_safe(
    schema_engine: Engine,
    test_session_factory: sessionmaker[Session],
) -> None:
    """Reference seeding initializes aesthetics, brands, and curated non-demo products safely."""
    code1, counts1 = run_reference_seed(session_factory=test_session_factory)
    assert code1 == 0
    assert counts1["aesthetics"]["created"] == 12
    assert counts1["brands"]["created"] >= 10
    assert counts1["curated_products"]["created"] == 28

    db = test_session_factory()
    try:
        aesthetic_ids_before = {
            row.name: row.id for row in db.scalars(select(Aesthetic)).all()
        }
        brand_ids_before = {
            row.name: row.id for row in db.scalars(select(Brand)).all()
        }
        product_ids_before = {
            row.product_url: row.id for row in db.scalars(select(Product)).all()
        }
        assert len(aesthetic_ids_before) == 12
        assert len(brand_ids_before) >= 10
        assert len(product_ids_before) == 28
        assert _count(db, User) == 0

        demo_count = int(
            db.scalar(
                select(func.count())
                .select_from(Product)
                .where(
                    or_(
                        Product.source == "demo_catalog",
                        Product.product_url.ilike("%example.com%"),
                    )
                )
            )
            or 0
        )
        assert demo_count == 0

        # Attach a wishlist FK to verify idempotent rerun never deletes or renumbers IDs.
        with transaction_scope(db):
            user = create_user(
                db,
                name="Wishlist Keeper",
                email="keeper@stylesense.test",
                password_hash="hashed_pw",
                is_active=True,
            )
            first_product_id = next(iter(product_ids_before.values()))
            add_to_wishlist(db, user.id, first_product_id, notes="Keep across reseed")
    finally:
        db.close()

    # Second run skips all existing rows and preserves primary-key IDs & wishlist FK.
    code2, counts2 = run_reference_seed(session_factory=test_session_factory)
    assert code2 == 0
    assert counts2["aesthetics"] == {"created": 0, "skipped": 12, "updated": 0}
    assert counts2["brands"] == {"created": 0, "skipped": 16, "updated": 0}
    assert counts2["curated_products"] == {"created": 0, "skipped": 28, "updated": 0}

    db2 = test_session_factory()
    try:
        assert _count(db2, Aesthetic) == 12
        assert _count(db2, Brand) == 16
        assert _count(db2, Product) == 28
        assert _count(db2, WishlistItem) == 1
        assert {row.name: row.id for row in db2.scalars(select(Aesthetic)).all()} == aesthetic_ids_before
        assert {row.name: row.id for row in db2.scalars(select(Brand)).all()} == brand_ids_before
        assert {row.product_url: row.id for row in db2.scalars(select(Product)).all()} == product_ids_before
    finally:
        db2.close()
