"""Targeted tests for production-safe reference-data seeding and startup prep."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.modules.auth.models import User
from app.modules.preferences.models import Brand
from app.modules.shopping.models import Product
from app.modules.style_dna.models import Aesthetic
from scripts.seed_reference_data import run_reference_seed


def _count(db: Session, model: type[object]) -> int:
    return int(db.scalar(select(func.count()).select_from(model)) or 0)


def test_production_reference_seed_is_idempotent_and_safe(
    schema_engine: Engine,
    test_session_factory: sessionmaker[Session],
) -> None:
    """Reference seeding initializes 12 aesthetics and 10 brands with zero demo records."""
    code1, counts1 = run_reference_seed(session_factory=test_session_factory)
    assert code1 == 0
    assert counts1["aesthetics"]["created"] == 12
    assert counts1["brands"]["created"] == 10

    db = test_session_factory()
    try:
        aesthetic_ids_before = {
            row.name: row.id for row in db.scalars(select(Aesthetic)).all()
        }
        brand_ids_before = {
            row.name: row.id for row in db.scalars(select(Brand)).all()
        }
        assert len(aesthetic_ids_before) == 12
        assert len(brand_ids_before) == 10
        assert _count(db, User) == 0
        assert _count(db, Product) == 0
    finally:
        db.close()

    # Second run skips all existing rows and preserves primary-key IDs
    code2, counts2 = run_reference_seed(session_factory=test_session_factory)
    assert code2 == 0
    assert counts2["aesthetics"] == {"created": 0, "skipped": 12, "updated": 0}
    assert counts2["brands"] == {"created": 0, "skipped": 10, "updated": 0}

    db2 = test_session_factory()
    try:
        assert _count(db2, Aesthetic) == 12
        assert _count(db2, Brand) == 10
        assert _count(db2, User) == 0
        assert _count(db2, Product) == 0
        assert {row.name: row.id for row in db2.scalars(select(Aesthetic)).all()} == aesthetic_ids_before
        assert {row.name: row.id for row in db2.scalars(select(Brand)).all()} == brand_ids_before
    finally:
        db2.close()
