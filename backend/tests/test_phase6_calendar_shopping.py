"""Focused Phase 6 API tests for Calendar and Shopping modules."""

from __future__ import annotations

from collections.abc import Generator
from datetime import datetime, timezone
from pathlib import Path

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import BACKEND_DIR
from app.database import create_db_engine, create_session_factory
from app.dependencies import get_current_user, get_db
from app.main import create_app
from app.modules.auth.models import User
from app.modules.auth.repository import create_user
from app.modules.closet.repository import create_clothing_item
from app.modules.recommendations.repository import create_outfit
from app.modules.shopping.repository import upsert_product
from app.services.database_service import transaction_scope


def _setup_phase6_env(
    tmp_path: Path,
) -> tuple[TestClient, object, sessionmaker[Session], Engine, dict[str, int]]:
    temp_db = tmp_path / "phase6_api.db"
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
                name="Alice Phase6",
                email="alice.p6@example.com",
                password_hash="hash_alice",
                is_active=True,
            )
            bob = create_user(
                db,
                name="Bob Phase6",
                email="bob.p6@example.com",
                password_hash="hash_bob",
                is_active=True,
            )
            inactive = create_user(
                db,
                name="Inactive Phase6",
                email="inactive.p6@example.com",
                password_hash="!unusable",
                is_active=False,
            )
            alice_shirt = create_clothing_item(
                db,
                alice.id,
                name="Alice Linen Shirt",
                category="top",
            )
            alice_trousers = create_clothing_item(
                db,
                alice.id,
                name="Alice Chinos",
                category="bottom",
            )
            bob_jacket = create_clothing_item(
                db,
                bob.id,
                name="Bob Leather Jacket",
                category="outerwear",
            )
            alice_outfit = create_outfit(
                db,
                alice.id,
                name="Alice Smart Casual",
                occasion="work",
                is_saved=True,
                clothing_item_ids=[alice_shirt.id, alice_trousers.id],
            )
            bob_outfit = create_outfit(
                db,
                bob.id,
                name="Bob Night Out",
                occasion="party",
                is_saved=True,
                clothing_item_ids=[bob_jacket.id],
            )
            prod_active_1 = upsert_product(
                db,
                name="Verified Linen Overshirt",
                category="top",
                product_url="https://verified-retailer.invalid/overshirt",
                price=299900,
                currency="INR",
                source="verified_partner",
                last_verified_at=datetime.now(timezone.utc),
                is_active=True,
            )
            prod_active_2 = upsert_product(
                db,
                name="Verified Suede Loafers",
                category="footwear",
                product_url="https://verified-retailer.invalid/loafers",
                price=499900,
                currency="INR",
                source="verified_partner",
                last_verified_at=datetime.now(timezone.utc),
                is_active=True,
            )
            prod_inactive = upsert_product(
                db,
                name="Discontinued Coat",
                category="outerwear",
                product_url="https://verified-retailer.invalid/discontinued",
                price=799900,
                currency="INR",
                source="verified_partner",
                is_active=False,
            )
            ids = {
                "alice_id": alice.id,
                "bob_id": bob.id,
                "inactive_id": inactive.id,
                "alice_shirt_id": alice_shirt.id,
                "alice_trousers_id": alice_trousers.id,
                "bob_jacket_id": bob_jacket.id,
                "alice_outfit_id": alice_outfit.id,
                "bob_outfit_id": bob_outfit.id,
                "prod_1_id": prod_active_1.id,
                "prod_2_id": prod_active_2.id,
                "prod_inactive_id": prod_inactive.id,
            }
    finally:
        db.close()

    app = create_app()

    def _override_get_db() -> Generator[Session, None, None]:
        session = session_factory()
        try:
            yield session
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    app.dependency_overrides[get_db] = _override_get_db
    return TestClient(app), app, session_factory, engine, ids


def _set_current_user(app: object, session_factory: sessionmaker[Session], user_id: int) -> None:
    def _override_user() -> User:
        db = session_factory()
        try:
            user = db.get(User, user_id)
            assert user is not None
            return user
        finally:
            db.close()

    app.dependency_overrides[get_current_user] = _override_user  # type: ignore[attr-defined]


def test_calendar_crud_and_date_filtering(tmp_path: Path) -> None:
    """Calendar supports create (outfit or wardrobe items), list, date filtering, update, delete."""
    client, app, session_factory, engine, ids = _setup_phase6_env(tmp_path)
    _set_current_user(app, session_factory, ids["alice_id"])
    try:
        with client:
            # Create via existing outfit_id
            create_1 = client.post(
                "/api/v1/calendar",
                json={
                    "outfit_id": ids["alice_outfit_id"],
                    "title": "Board Presentation",
                    "event_date": "2026-12-10",
                    "occasion": "work",
                    "notes": "Iron the shirt",
                },
            )
            assert create_1.status_code == 201
            e1 = create_1.json()
            assert e1["outfit_id"] == ids["alice_outfit_id"]
            assert e1["title"] == "Board Presentation"
            assert e1["event_date"] == "2026-12-10"
            assert e1["occasion"] == "work"
            assert e1["notes"] == "Iron the shirt"
            assert e1["outfit"]["name"] == "Alice Smart Casual"

            # Create via wardrobe clothing_item_ids
            create_2 = client.post(
                "/api/v1/calendar",
                json={
                    "clothing_item_ids": [ids["alice_shirt_id"], ids["alice_trousers_id"]],
                    "title": "Weekend Brunch",
                    "event_date": "2026-12-20",
                    "occasion": "casual",
                },
            )
            assert create_2.status_code == 201
            e2 = create_2.json()
            assert e2["outfit_id"] != ids["alice_outfit_id"]
            assert e2["title"] == "Weekend Brunch"

            # List all
            list_all = client.get("/api/v1/calendar")
            assert list_all.status_code == 200
            assert list_all.json()["count"] == 2

            # Filter by single date
            by_date = client.get("/api/v1/calendar?event_date=2026-12-10")
            assert by_date.status_code == 200
            assert by_date.json()["count"] == 1
            assert by_date.json()["items"][0]["id"] == e1["id"]

            # Filter by date range
            by_range = client.get("/api/v1/calendar?start_date=2026-12-15&end_date=2026-12-31")
            assert by_range.status_code == 200
            assert by_range.json()["count"] == 1
            assert by_range.json()["items"][0]["id"] == e2["id"]

            # Filter by year and month
            by_month = client.get("/api/v1/calendar?year=2026&month=12")
            assert by_month.status_code == 200
            assert by_month.json()["count"] == 2

            # Get single
            get_one = client.get(f"/api/v1/calendar/{e1['id']}")
            assert get_one.status_code == 200
            assert get_one.json()["title"] == "Board Presentation"

            # Update
            updated = client.patch(
                f"/api/v1/calendar/{e1['id']}",
                json={"title": "Updated Presentation", "notes": None},
            )
            assert updated.status_code == 200
            assert updated.json()["title"] == "Updated Presentation"
            assert updated.json()["notes"] is None

            # Delete
            deleted = client.delete(f"/api/v1/calendar/{e1['id']}")
            assert deleted.status_code == 200
            assert client.get(f"/api/v1/calendar/{e1['id']}").status_code == 404
            assert client.get("/api/v1/calendar").json()["count"] == 1
    finally:
        app.dependency_overrides.clear()  # type: ignore[attr-defined]
        engine.dispose()


def test_shopping_crud_status_and_validation(tmp_path: Path) -> None:
    """Shopping supports create, list, filter, update details, purchased/pending toggle, delete."""
    client, app, session_factory, engine, ids = _setup_phase6_env(tmp_path)
    _set_current_user(app, session_factory, ids["alice_id"])
    try:
        with client:
            # Add catalog items to shopping list
            add_1 = client.post(
                "/api/v1/shopping",
                json={"product_id": ids["prod_1_id"], "notes": "Check medium size"},
            )
            assert add_1.status_code == 201
            item_1 = add_1.json()
            assert item_1["product_id"] == ids["prod_1_id"]
            assert item_1["name"] == "Verified Linen Overshirt"
            assert item_1["category"] == "top"
            assert item_1["price"] == 299900
            assert item_1["product_url"] == "https://verified-retailer.invalid/overshirt"
            assert item_1["notes"] == "Check medium size"
            assert item_1["status"] == "pending"

            add_2 = client.post(
                "/api/v1/shopping",
                json={"product_id": ids["prod_2_id"], "status": "pending"},
            )
            assert add_2.status_code == 201

            # Duplicate product rejected with 409
            dup = client.post(
                "/api/v1/shopping",
                json={"product_id": ids["prod_1_id"]},
            )
            assert dup.status_code == 409

            # Inactive or missing product rejected with 404
            assert client.post("/api/v1/shopping", json={"product_id": ids["prod_inactive_id"]}).status_code == 404
            assert client.post("/api/v1/shopping", json={"product_id": 999999}).status_code == 404

            # List all
            listed = client.get("/api/v1/shopping")
            assert listed.status_code == 200
            assert listed.json()["count"] == 2

            # Update notes
            patched = client.patch(
                f"/api/v1/shopping/{ids['prod_1_id']}",
                json={"notes": "Ordered online"},
            )
            assert patched.status_code == 200
            assert patched.json()["notes"] == "Ordered online"
            assert patched.json()["status"] == "pending"

            # Mark as purchased via /status
            marked_purchased = client.patch(
                f"/api/v1/shopping/{ids['prod_1_id']}/status",
                json={"status": "purchased"},
            )
            assert marked_purchased.status_code == 200
            assert marked_purchased.json()["status"] == "purchased"

            # Filter by status and category
            purchased_list = client.get("/api/v1/shopping?status=purchased")
            assert purchased_list.status_code == 200
            assert purchased_list.json()["count"] == 1
            assert purchased_list.json()["items"][0]["product_id"] == ids["prod_1_id"]

            pending_footwear = client.get("/api/v1/shopping?status=pending&category=footwear")
            assert pending_footwear.status_code == 200
            assert pending_footwear.json()["count"] == 1
            assert pending_footwear.json()["items"][0]["product_id"] == ids["prod_2_id"]

            # Mark back to pending
            marked_pending = client.patch(
                f"/api/v1/shopping/{ids['prod_1_id']}/status",
                json={"status": "pending"},
            )
            assert marked_pending.status_code == 200
            assert marked_pending.json()["status"] == "pending"

            # Delete item
            deleted = client.delete(f"/api/v1/shopping/{ids['prod_1_id']}")
            assert deleted.status_code == 200
            assert client.get(f"/api/v1/shopping/{ids['prod_1_id']}").status_code == 404
            assert client.delete(f"/api/v1/shopping/{ids['prod_1_id']}").status_code == 404
            assert client.get("/api/v1/shopping").json()["count"] == 1
    finally:
        app.dependency_overrides.clear()  # type: ignore[attr-defined]
        engine.dispose()


def test_phase6_auth_isolation_and_invalid_inputs(tmp_path: Path) -> None:
    """Enforce JWT auth, inactive user 403, cross-user isolation, and input validation."""
    client, app, session_factory, engine, ids = _setup_phase6_env(tmp_path)
    try:
        with client:
            # 1. Unauthenticated requests rejected with 401 (X-User-ID ignored)
            for method, path, body in (
                ("GET", "/api/v1/calendar", None),
                ("POST", "/api/v1/calendar", {"outfit_id": ids["bob_outfit_id"], "title": "Hack", "event_date": "2026-12-10"}),
                ("GET", "/api/v1/calendar/1", None),
                ("PATCH", "/api/v1/calendar/1", {"title": "Hack"}),
                ("DELETE", "/api/v1/calendar/1", None),
                ("GET", "/api/v1/shopping", None),
                ("POST", "/api/v1/shopping", {"product_id": ids["prod_1_id"]}),
                ("GET", f"/api/v1/shopping/{ids['prod_1_id']}", None),
                ("PATCH", f"/api/v1/shopping/{ids['prod_1_id']}", {"notes": "Hack"}),
                ("PATCH", f"/api/v1/shopping/{ids['prod_1_id']}/status", {"status": "purchased"}),
                ("DELETE", f"/api/v1/shopping/{ids['prod_1_id']}", None),
            ):
                res = client.request(
                    method,
                    path,
                    headers={"X-User-ID": str(ids["bob_id"]), "Authorization": "Bearer invalid"},
                    json=body,
                )
                assert res.status_code == 401

            # 2. Inactive user rejected with 403
            _set_current_user(app, session_factory, ids["inactive_id"])
            assert client.get("/api/v1/calendar").status_code == 403
            assert client.get("/api/v1/shopping").status_code == 403

            # 3. Bob creates a calendar event and shopping item
            _set_current_user(app, session_factory, ids["bob_id"])
            bob_event = client.post(
                "/api/v1/calendar",
                json={
                    "outfit_id": ids["bob_outfit_id"],
                    "title": "Bob Gala",
                    "event_date": "2026-12-25",
                },
            )
            assert bob_event.status_code == 201
            bob_event_id = bob_event.json()["id"]

            bob_shop = client.post(
                "/api/v1/shopping",
                json={"product_id": ids["prod_1_id"], "notes": "Bob private note"},
            )
            assert bob_shop.status_code == 201

            # 4. Alice cannot access or mutate Bob's records or schedule Bob's outfit/clothes
            _set_current_user(app, session_factory, ids["alice_id"])
            assert client.get("/api/v1/calendar").json()["count"] == 0
            assert client.get(f"/api/v1/calendar/{bob_event_id}").status_code == 404
            assert client.patch(f"/api/v1/calendar/{bob_event_id}", json={"title": "Stolen"}).status_code == 404
            assert client.delete(f"/api/v1/calendar/{bob_event_id}").status_code == 404
            assert (
                client.post(
                    "/api/v1/calendar",
                    json={"outfit_id": ids["bob_outfit_id"], "title": "Hijack", "event_date": "2026-12-25"},
                ).status_code
                == 404
            )
            assert (
                client.post(
                    "/api/v1/calendar",
                    json={"clothing_item_ids": [ids["bob_jacket_id"]], "title": "Hijack", "event_date": "2026-12-25"},
                ).status_code
                == 404
            )

            assert client.get("/api/v1/shopping").json()["count"] == 0
            assert client.get(f"/api/v1/shopping/{ids['prod_1_id']}").status_code == 404
            assert client.patch(f"/api/v1/shopping/{ids['prod_1_id']}", json={"notes": "Stolen"}).status_code == 404
            assert client.patch(f"/api/v1/shopping/{ids['prod_1_id']}/status", json={"status": "purchased"}).status_code == 404
            assert client.delete(f"/api/v1/shopping/{ids['prod_1_id']}").status_code == 404

            # 5. Invalid IDs and invalid inputs return 422
            assert client.get("/api/v1/calendar/0").status_code == 422
            assert client.get("/api/v1/shopping/0").status_code == 422
            assert client.get("/api/v1/calendar?start_date=2026-12-20&end_date=2026-12-10").status_code == 422
            assert client.get("/api/v1/calendar?start_date=2026-12-10").status_code == 422
            assert client.get("/api/v1/calendar?event_date=2026-12-10&year=2026&month=12").status_code == 422
            assert (
                client.post(
                    "/api/v1/calendar",
                    json={"title": "Missing Source", "event_date": "2026-12-10"},
                ).status_code
                == 422
            )
            assert (
                client.post(
                    "/api/v1/calendar",
                    json={
                        "outfit_id": ids["alice_outfit_id"],
                        "clothing_item_ids": [ids["alice_shirt_id"]],
                        "title": "Both Sources",
                        "event_date": "2026-12-10",
                    },
                ).status_code
                == 422
            )
            assert client.post("/api/v1/shopping", json={"product_id": 0}).status_code == 422
            assert client.post("/api/v1/shopping", json={"product_id": ids["prod_1_id"], "status": "shipped"}).status_code == 422
            assert client.patch(f"/api/v1/shopping/{ids['prod_1_id']}", json={}).status_code == 422
    finally:
        app.dependency_overrides.clear()  # type: ignore[attr-defined]
        engine.dispose()
