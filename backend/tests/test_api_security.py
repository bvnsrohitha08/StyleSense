"""Security, fail-closed auth, and cross-user isolation tests for FastAPI routes."""

from __future__ import annotations

from collections.abc import Generator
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
from app.services.database_service import transaction_scope


def _setup_security_env(
    tmp_path: Path,
) -> tuple[TestClient, object, sessionmaker[Session], Engine, dict[str, int]]:
    temp_db = tmp_path / "api_security.db"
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
                name="Alice Sec",
                email="alice.sec@example.com",
                password_hash="secret_hash_alice",
                is_active=True,
            )
            bob = create_user(
                db,
                name="Bob Sec",
                email="bob.sec@example.com",
                password_hash="secret_hash_bob",
                is_active=True,
            )
            inactive = create_user(
                db,
                name="Inactive Demo",
                email="inactive.sec@example.com",
                password_hash="!unusable",
                is_active=False,
            )
            bob_item = create_clothing_item(
                db,
                bob.id,
                name="Bob Private Jacket",
                category="outerwear",
            )
            ids = {
                "alice_id": alice.id,
                "bob_id": bob.id,
                "inactive_id": inactive.id,
                "bob_item_id": bob_item.id,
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


def test_unauthenticated_private_requests_rejected_fail_closed(tmp_path: Path) -> None:
    """All private routes reject unauthenticated requests and ignore X-User-ID headers."""
    client, _app, _sf, engine, ids = _setup_security_env(tmp_path)
    try:
        with client:
            for method, path in (
                ("GET", "/api/v1/users/me"),
                ("GET", "/api/v1/style-dna"),
                ("GET", "/api/v1/preferences"),
                ("GET", "/api/v1/closet"),
                ("POST", "/api/v1/closet"),
                ("GET", f"/api/v1/closet/{ids['bob_item_id']}"),
                ("PATCH", f"/api/v1/closet/{ids['bob_item_id']}"),
                ("DELETE", f"/api/v1/closet/{ids['bob_item_id']}"),
            ):
                res = client.request(
                    method,
                    path,
                    headers={"X-User-ID": str(ids["bob_id"]), "Authorization": "Bearer fake"},
                    json={"name": "Bypass", "category": "top"} if method == "POST" else None,
                )
                assert res.status_code == 401
    finally:
        engine.dispose()


def test_inactive_user_rejected_with_403(tmp_path: Path) -> None:
    """Inactive users (such as demo accounts) are rejected with 403 Forbidden."""
    client, app, session_factory, engine, ids = _setup_security_env(tmp_path)

    def _override_inactive() -> User:
        db = session_factory()
        try:
            user = db.get(User, ids["inactive_id"])
            assert user is not None
            return user
        finally:
            db.close()

    app.dependency_overrides[get_current_user] = _override_inactive
    try:
        with client:
            assert client.get("/api/v1/users/me").status_code == 403
            assert client.get("/api/v1/closet").status_code == 403
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_cross_user_read_update_delete_rejected_and_secrets_excluded(tmp_path: Path) -> None:
    """User A cannot read, update, or delete User B's items and secrets are never exposed."""
    client, app, session_factory, engine, ids = _setup_security_env(tmp_path)

    def _override_alice() -> User:
        db = session_factory()
        try:
            user = db.get(User, ids["alice_id"])
            assert user is not None
            return user
        finally:
            db.close()

    app.dependency_overrides[get_current_user] = _override_alice
    try:
        with client:
            me_res = client.get("/api/v1/users/me")
            assert me_res.status_code == 200
            assert "secret_hash_alice" not in me_res.text
            assert "password_hash" not in me_res.json()

            bob_item_id = ids["bob_item_id"]
            assert client.get(f"/api/v1/closet/{bob_item_id}").status_code == 404
            assert (
                client.patch(
                    f"/api/v1/closet/{bob_item_id}",
                    json={"name": "Hijacked"},
                ).status_code
                == 404
            )
            assert client.delete(f"/api/v1/closet/{bob_item_id}").status_code == 404
            assert client.get("/api/v1/closet").json()["count"] == 0
    finally:
        app.dependency_overrides.clear()
        engine.dispose()
