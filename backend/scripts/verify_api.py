"""FastAPI database integration verification script using a temporary database."""

from __future__ import annotations

from collections.abc import Generator
from datetime import datetime, timezone
from pathlib import Path
import tempfile

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import BACKEND_DIR
from app.database import create_db_engine, create_session_factory
from app.dependencies import get_current_user, get_db
from app.main import create_app
from app.modules.auth.models import User
from app.modules.auth.repository import create_user
from app.modules.closet.repository import create_clothing_item
from app.modules.preferences.repository import upsert_preferences
from app.modules.shopping.repository import upsert_product
from app.modules.style_dna.repository import upsert_style_dna
from app.services.database_service import transaction_scope
from scripts.seed_database import seed_catalog


def _record(results: list[bool], label: str, passed: bool, detail: str) -> None:
    status = "PASS" if passed else "FAIL"
    print(f"[{status}] {label}: {detail}")
    results.append(passed)


def run_api_verification() -> int:
    """Verify FastAPI database integration against an Alembic-migrated temp DB."""
    results: list[bool] = []

    with tempfile.TemporaryDirectory() as tmp_dir:
        temp_db = Path(tmp_dir) / "verify_api.db"
        alembic_cfg = Config(str(BACKEND_DIR / "alembic.ini"))
        alembic_cfg.set_main_option("sqlalchemy.url", f"sqlite:///{temp_db.as_posix()}")
        command.upgrade(alembic_cfg, "head")

        engine = create_db_engine(f"sqlite:///{temp_db.as_posix()}", enable_wal=False)
        session_factory = create_session_factory(engine)

        setup_db = session_factory()
        try:
            with transaction_scope(setup_db):
                counts = {
                    "aesthetics": {"created": 0, "skipped": 0, "updated": 0},
                    "brands": {"created": 0, "skipped": 0, "updated": 0},
                    "products": {"created": 0, "skipped": 0, "updated": 0},
                }
                seed_catalog(setup_db, counts)
                upsert_product(
                    setup_db,
                    name="Verified Retail Kurta",
                    category="top",
                    product_url="https://retailer.invalid/kurta-1",
                    price=249900,
                    currency="INR",
                    source="verified_partner",
                    last_verified_at=datetime.now(timezone.utc),
                )
                alice = create_user(
                    setup_db,
                    name="Alice API",
                    email="alice.api@example.com",
                    password_hash="hashed_pw_a",
                    is_active=True,
                )
                bob = create_user(
                    setup_db,
                    name="Bob API",
                    email="bob.api@example.com",
                    password_hash="hashed_pw_b",
                    is_active=True,
                )
                upsert_style_dna(
                    setup_db,
                    alice.id,
                    user_type="Minimalist",
                    preferred_colors=["ivory", "navy"],
                )
                upsert_preferences(
                    setup_db,
                    alice.id,
                    preferred_fabrics=["linen"],
                    budget_min=100000,
                    budget_max=300000,
                )
                bob_item = create_clothing_item(
                    setup_db,
                    bob.id,
                    name="Bob Secret Blazer",
                    category="outerwear",
                )
                alice_id = alice.id
                bob_item_id = bob_item.id
        finally:
            setup_db.close()

        app = create_app()

        def _override_get_db() -> Generator[Session, None, None]:
            db = session_factory()
            try:
                yield db
            except Exception:
                db.rollback()
                raise
            finally:
                db.close()

        app.dependency_overrides[get_db] = _override_get_db

        try:
            with TestClient(app) as client:
                # 1. Startup + Health
                health_res = client.get("/health")
                _record(
                    results,
                    "Application startup & /health",
                    health_res.status_code == 200 and health_res.json().get("status") == "ok",
                    f"status={health_res.status_code}",
                )

                # 2. DB Health
                db_health_res = client.get("/health/database")
                _record(
                    results,
                    "Database connectivity /health/database",
                    db_health_res.status_code == 200
                    and db_health_res.json() == {"status": "ok", "database": "connected"},
                    f"body={db_health_res.json()}",
                )

                # 3. OpenAPI docs
                openapi_res = client.get("/openapi.json")
                docs_res = client.get("/docs")
                _record(
                    results,
                    "OpenAPI documentation",
                    openapi_res.status_code == 200
                    and docs_res.status_code == 200
                    and openapi_res.json().get("info", {}).get("title") == "StyleSense API",
                    f"title={openapi_res.json().get('info', {}).get('title')}",
                )

                # 4. Public catalog endpoints
                aes_res = client.get("/api/v1/aesthetics?limit=5")
                brands_res = client.get("/api/v1/brands?limit=5")
                prod_real_res = client.get("/api/v1/products")
                prod_demo_res = client.get("/api/v1/products?include_demo=true")
                catalog_ok = (
                    aes_res.status_code == 200
                    and aes_res.json()["count"] == 5
                    and brands_res.status_code == 200
                    and brands_res.json()["count"] == 5
                    and prod_real_res.status_code == 200
                    and prod_real_res.json()["count"] == 1
                    and prod_real_res.json()["items"][0]["is_demonstration"] is False
                    and prod_demo_res.status_code == 200
                    and prod_demo_res.json()["count"] == 20
                )
                _record(
                    results,
                    "Public catalog endpoints",
                    catalog_ok,
                    f"real_products={prod_real_res.json()['count']}, dev_demo_products={prod_demo_res.json()['count']}",
                )

                # 5. Request validation
                bad_page = client.get("/api/v1/aesthetics?limit=500")
                _record(
                    results,
                    "Request validation",
                    bad_page.status_code == 422,
                    f"invalid limit status={bad_page.status_code}",
                )

                # 6. Private endpoint auth protection (fail-closed)
                unauth_me = client.get("/api/v1/users/me", headers={"X-User-ID": str(alice_id)})
                unauth_closet = client.get("/api/v1/closet")
                _record(
                    results,
                    "Private endpoint fail-closed authentication",
                    unauth_me.status_code == 401 and unauth_closet.status_code == 401,
                    f"/users/me={unauth_me.status_code}, /closet={unauth_closet.status_code} (real JWT auth not yet implemented; fails closed)",
                )

                # 7. Representative authenticated DB operations (dependency override only)
                def _override_current_user() -> User:
                    check_db = session_factory()
                    try:
                        user = check_db.get(User, alice_id)
                        assert user is not None
                        return user
                    finally:
                        check_db.close()

                app.dependency_overrides[get_current_user] = _override_current_user

                me_res = client.get("/api/v1/users/me")
                dna_res = client.get("/api/v1/style-dna")
                pref_res = client.get("/api/v1/preferences")
                create_res = client.post(
                    "/api/v1/closet",
                    json={"name": "API Linen Shirt", "category": "top", "color": "ivory"},
                )
                item_id = create_res.json().get("id")
                list_res = client.get("/api/v1/closet")
                patch_res = client.patch(f"/api/v1/closet/{item_id}", json={"color": "cream"})
                cross_res = client.get(f"/api/v1/closet/{bob_item_id}")
                del_res = client.delete(f"/api/v1/closet/{item_id}")
                list_after_del = client.get("/api/v1/closet")

                auth_ops_ok = (
                    me_res.status_code == 200
                    and "password_hash" not in me_res.json()
                    and dna_res.status_code == 200
                    and pref_res.status_code == 200
                    and create_res.status_code == 201
                    and list_res.json()["count"] == 1
                    and patch_res.status_code == 200
                    and patch_res.json()["color"] == "cream"
                    and cross_res.status_code == 404
                    and del_res.status_code == 200
                    and del_res.json()["is_active"] is False
                    and list_after_del.json()["count"] == 0
                )
                _record(
                    results,
                    "Representative authenticated DB operations (test override)",
                    auth_ops_ok,
                    "profile, style-dna, preferences, closet CRUD & cross-user 404 verified",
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
            app.dependency_overrides.clear()
            engine.dispose()

    print(f"\nSummary: {sum(results)}/{len(results)} API verification checks passed.")
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(run_api_verification())
