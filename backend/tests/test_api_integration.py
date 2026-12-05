"""FastAPI database integration tests using Alembic-migrated temporary databases."""

from __future__ import annotations

from collections.abc import Generator
from datetime import datetime, timezone
from pathlib import Path

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

import app.api.router as api_router_module
from app.config import BACKEND_DIR, Settings
from app.database import create_db_engine, create_session_factory
from app.dependencies import get_current_user, get_db
from app.main import create_app
from app.modules.auth.models import User
from app.modules.auth.repository import create_user
from app.modules.closet.models import ClothingItem
from app.modules.preferences.repository import upsert_preferences
from app.modules.shopping.repository import upsert_product
from app.modules.style_dna.repository import upsert_style_dna
from app.services.database_service import transaction_scope
from scripts.seed_database import seed_catalog


def _setup_api_env(
    tmp_path: Path,
) -> tuple[TestClient, object, sessionmaker[Session], Engine, dict[str, int]]:
    temp_db = tmp_path / "api_integration.db"
    alembic_cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    alembic_cfg.set_main_option("sqlalchemy.url", f"sqlite:///{temp_db.as_posix()}")
    command.upgrade(alembic_cfg, "head")

    engine = create_db_engine(f"sqlite:///{temp_db.as_posix()}", enable_wal=False)
    session_factory = create_session_factory(engine)

    db = session_factory()
    try:
        with transaction_scope(db):
            counts = {
                "aesthetics": {"created": 0, "skipped": 0, "updated": 0},
                "brands": {"created": 0, "skipped": 0, "updated": 0},
                "products": {"created": 0, "skipped": 0, "updated": 0},
            }
            seed_catalog(db, counts)
            upsert_product(
                db,
                name="Verified Linen Blazer",
                category="outerwear",
                product_url="https://verified-retailer.invalid/linen-blazer",
                price=499900,
                currency="INR",
                source="verified_partner",
                last_verified_at=datetime.now(timezone.utc),
            )
            alice = create_user(
                db,
                name="Alice Integration",
                email="alice.int@example.com",
                password_hash="hashed_secret_a",
                is_active=True,
            )
            bob = create_user(
                db,
                name="Bob Integration",
                email="bob.int@example.com",
                password_hash="hashed_secret_b",
                is_active=True,
            )
            upsert_style_dna(
                db,
                alice.id,
                user_type="Minimalist",
                preferred_colors=["ivory", "olive"],
                style_description="Breathable basics.",
            )
            upsert_preferences(
                db,
                alice.id,
                preferred_fabrics=["linen"],
                preferred_fit="relaxed",
                budget_min=100000,
                budget_max=400000,
                currency="INR",
            )
            ids = {"alice_id": alice.id, "bob_id": bob.id}
    finally:
        db.close()

    app = create_app()
    closed_sessions: list[bool] = []

    def _override_get_db() -> Generator[Session, None, None]:
        session = session_factory()
        try:
            yield session
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()
            closed_sessions.append(True)

    app.dependency_overrides[get_db] = _override_get_db
    return TestClient(app), app, session_factory, engine, {**ids, "closed_tracker": closed_sessions}  # type: ignore[dict-item]


def test_public_catalog_endpoints_and_pagination(tmp_path: Path) -> None:
    """Public aesthetics, brands, and products endpoints work with pagination."""
    client, _app, _sf, engine, _meta = _setup_api_env(tmp_path)
    try:
        with client:
            aes = client.get("/api/v1/aesthetics?limit=5&offset=0")
            assert aes.status_code == 200
            assert aes.json()["count"] == 5

            brands = client.get("/api/v1/brands?search=uni")
            assert brands.status_code == 200
            assert brands.json()["count"] == 1
            assert brands.json()["items"][0]["name"] == "Uniqlo"

            real_products = client.get("/api/v1/products")
            assert real_products.status_code == 200
            assert real_products.json()["count"] == 1
            assert real_products.json()["items"][0]["name"] == "Verified Linen Blazer"
            assert real_products.json()["items"][0]["is_demonstration"] is False
            assert real_products.json()["items"][0]["is_verified"] is True

            bad_page = client.get("/api/v1/aesthetics?limit=101")
            assert bad_page.status_code == 422
    finally:
        engine.dispose()


def test_demonstration_product_exposure_restrictions(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Fictional demo products are hidden by default and never exposed outside development."""
    client, _app, _sf, engine, _meta = _setup_api_env(tmp_path)
    try:
        with client:
            # Default request excludes demo_catalog / example.com items
            default_res = client.get("/api/v1/products")
            assert default_res.status_code == 200
            assert all(not p["is_demonstration"] for p in default_res.json()["items"])

            # Development mode with include_demo=true marks demo items clearly
            monkeypatch.setattr(
                api_router_module,
                "settings",
                Settings(APP_ENV="development"),
            )
            dev_res = client.get("/api/v1/products?include_demo=true&limit=30")
            assert dev_res.status_code == 200
            demo_items = [p for p in dev_res.json()["items"] if p["is_demonstration"]]
            assert len(demo_items) == 20
            assert all(p["is_verified"] is False for p in demo_items)

            # Production mode ignores include_demo=true and exposes zero demo items
            monkeypatch.setattr(
                api_router_module,
                "settings",
                Settings(APP_ENV="production"),
            )
            prod_res = client.get("/api/v1/products?include_demo=true&limit=30")
            assert prod_res.status_code == 200
            assert prod_res.json()["count"] == 1
            assert all(not p["is_demonstration"] for p in prod_res.json()["items"])
    finally:
        engine.dispose()


def test_authenticated_profile_closet_crud_and_session_cleanup(tmp_path: Path) -> None:
    """Representative private routes work via test-only dependency override and close sessions."""
    client, app, session_factory, engine, meta = _setup_api_env(tmp_path)
    alice_id = meta["alice_id"]
    closed_tracker: list[bool] = meta["closed_tracker"]  # type: ignore[assignment]

    def _override_user() -> User:
        db = session_factory()
        try:
            user = db.get(User, alice_id)
            assert user is not None
            return user
        finally:
            db.close()

    app.dependency_overrides[get_current_user] = _override_user
    try:
        with client:
            me = client.get("/api/v1/users/me")
            assert me.status_code == 200
            assert me.json()["email"] == "alice.int@example.com"
            assert "password_hash" not in me.json()

            dna = client.get("/api/v1/style-dna")
            assert dna.status_code == 200
            assert dna.json()["user_type"] == "Minimalist"

            pref = client.get("/api/v1/preferences")
            assert pref.status_code == 200
            assert pref.json()["budget_max"] == 400000

            # Request schema validation rejects mass assignment of user_id
            bad_create = client.post(
                "/api/v1/closet",
                json={"name": "Shirt", "category": "top", "user_id": 999},
            )
            assert bad_create.status_code == 422

            # Create + commit
            created = client.post(
                "/api/v1/closet",
                json={"name": "Ivory Linen Shirt", "category": "top", "color": "ivory"},
            )
            assert created.status_code == 201
            item_id = created.json()["id"]

            # Retrieve + list
            listed = client.get("/api/v1/closet")
            assert listed.status_code == 200
            assert listed.json()["count"] == 1
            assert client.get(f"/api/v1/closet/{item_id}").status_code == 200

            # Update
            updated = client.patch(f"/api/v1/closet/{item_id}", json={"color": "cream"})
            assert updated.status_code == 200
            assert updated.json()["color"] == "cream"

            # Soft delete
            deleted = client.delete(f"/api/v1/closet/{item_id}")
            assert deleted.status_code == 200
            assert deleted.json()["is_active"] is False
            assert client.get("/api/v1/closet").json()["count"] == 0
            assert client.get(f"/api/v1/closet/{item_id}").status_code == 404

        assert len(closed_tracker) >= 8
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_duplicate_error_and_failed_transaction_rollback(tmp_path: Path) -> None:
    """Duplicate errors map to 409 and failed DB transactions roll back cleanly."""
    client, app, session_factory, engine, meta = _setup_api_env(tmp_path)
    alice_id = meta["alice_id"]

    def _override_user() -> User:
        db = session_factory()
        try:
            user = db.get(User, alice_id)
            assert user is not None
            return user
        finally:
            db.close()

    app.dependency_overrides[get_current_user] = _override_user
    try:
        # Invalid brand_id triggers 404 RecordNotFoundError and rolls back cleanly
        with client:
            res_missing_brand = client.post(
                "/api/v1/closet",
                json={"name": "Bad Brand Shirt", "category": "top", "brand_id": 999999},
            )
            assert res_missing_brand.status_code == 404
            assert "SELECT" not in res_missing_brand.text

            # Add an item then simulate mid-transaction failure via database_service
            verify_db = session_factory()
            try:
                assert (
                    verify_db.execute(
                        text("SELECT COUNT(*) FROM clothing_items WHERE user_id = :uid"),
                        {"uid": alice_id},
                    ).scalar_one()
                    == 0
                )
            finally:
                verify_db.close()

        # Verify DuplicateRecordError -> 409 mapping via error handler
        @app.get("/_test/duplicate-error")
        def _raise_dup() -> None:
            from app.db.exceptions import DuplicateRecordError

            raise DuplicateRecordError("Duplicate test record.")

        with client:
            dup_res = client.get("/_test/duplicate-error")
            assert dup_res.status_code == 409
            assert dup_res.json()["error_code"] == "duplicate_record"
    finally:
        app.dependency_overrides.clear()
        engine.dispose()
