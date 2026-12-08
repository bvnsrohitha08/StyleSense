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
    """Reference seeding initializes aesthetics/brands safely and suppresses unpermitted curated rows."""
    code1, counts1 = run_reference_seed(session_factory=test_session_factory)
    assert code1 == 0
    assert counts1["aesthetics"]["created"] == 12
    assert counts1["brands"]["created"] >= 10
    # Unpermitted retail curated entries are not seeded into fresh databases.
    assert counts1["curated_products"] == {"created": 0, "skipped": 28, "updated": 0}

    db = test_session_factory()
    try:
        aesthetic_ids_before = {
            row.name: row.id for row in db.scalars(select(Aesthetic)).all()
        }
        brand_ids_before = {
            row.name: row.id for row in db.scalars(select(Brand)).all()
        }
        assert len(aesthetic_ids_before) == 12
        assert len(brand_ids_before) == 16
        assert _count(db, Product) == 0
        assert _count(db, User) == 0

        # Simulate pre-existing legacy curated product referenced by a user's WishlistItem.
        rare_brand = db.scalars(select(Brand).where(Brand.name == "Rare Rabbit")).one()
        with transaction_scope(db):
            user = create_user(
                db,
                name="Wishlist Keeper",
                email="keeper@stylesense.test",
                password_hash="hashed_pw",
                is_active=True,
            )
            legacy_prod = Product(
                brand_id=rare_brand.id,
                name="Rare Rabbit Men's Oxfom-Ss27 Light Blue Cotton Spread Collar Regular Fit Plain Shirt",
                category="top",
                description="Proprietary description to suppress",
                price=349900,
                currency="INR",
                product_url="https://thehouseofrare.com/products/oxfom-ss27-mens-shirt-light-blue",
                image_url="https://cdn.shopify.com/s/files/example.webp",
                source="curated_catalog",
                is_active=True,
            )
            db.add(legacy_prod)
            db.flush()
            legacy_prod_id = legacy_prod.id
            add_to_wishlist(db, user.id, legacy_prod_id, notes="Keep across reseed")
    finally:
        db.close()

    # Re-running reference seed suppresses unresolved product content in place while preserving IDs & wishlist FKs.
    code2, counts2 = run_reference_seed(session_factory=test_session_factory)
    assert code2 == 0
    assert counts2["aesthetics"] == {"created": 0, "skipped": 12, "updated": 0}
    assert counts2["brands"] == {"created": 0, "skipped": 16, "updated": 0}
    assert counts2["curated_products"] == {"created": 0, "skipped": 27, "updated": 1}

    # Third run is completely idempotent (updated=0, skipped=28).
    code3, counts3 = run_reference_seed(session_factory=test_session_factory)
    assert code3 == 0
    assert counts3["curated_products"] == {"created": 0, "skipped": 28, "updated": 0}

    db2 = test_session_factory()
    try:
        assert _count(db2, Aesthetic) == 12
        assert _count(db2, Brand) == 16
        assert _count(db2, Product) == 1
        assert _count(db2, WishlistItem) == 1
        preserved = db2.get(Product, legacy_prod_id)
        assert preserved is not None
        assert preserved.is_active is False
        assert preserved.image_url is None
        assert preserved.description is None
        assert preserved.last_verified_at is None
        assert {row.name: row.id for row in db2.scalars(select(Aesthetic)).all()} == aesthetic_ids_before
        assert {row.name: row.id for row in db2.scalars(select(Brand)).all()} == brand_ids_before
    finally:
        db2.close()
