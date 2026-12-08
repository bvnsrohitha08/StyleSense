"""End-to-end JWT Bearer authentication tests against isolated temporary databases."""

from __future__ import annotations

from collections.abc import Generator
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
import jwt
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.config import BACKEND_DIR, settings
from app.database import create_db_engine, create_session_factory
from app.dependencies import get_db
from app.main import create_app
from app.modules.auth.models import User
from app.services.database_service import transaction_scope

_TEST_JWT_SECRET = "stylesense-ci-temp-jwt-secret-key-at-least-32-chars"


def _make_auth_client(tmp_path: Path) -> tuple[TestClient, Engine, object]:
    temp_db = tmp_path / "auth_jwt.db"
    alembic_cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    alembic_cfg.set_main_option("sqlalchemy.url", f"sqlite:///{temp_db.as_posix()}")
    command.upgrade(alembic_cfg, "head")

    engine = create_db_engine(f"sqlite:///{temp_db.as_posix()}", enable_wal=False)
    session_factory = create_session_factory(engine)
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
    return TestClient(app), engine, session_factory


def test_real_jwt_register_login_profile_logout_and_isolation(tmp_path: Path) -> None:
    """Verify full JWT registration, bcrypt hashing, Bearer auth, profile updates, and isolation."""
    client, engine, session_factory = _make_auth_client(tmp_path)
    try:
        with patch.object(settings, "jwt_secret_key", _TEST_JWT_SECRET), client:
            # Password length validation (<8 and >72 bytes rejected)
            short_pw = client.post(
                "/api/v1/auth/register",
                json={"name": "Alice", "email": "alice.jwt@example.com", "password": "short"},
            )
            assert short_pw.status_code == 422

            long_pw = client.post(
                "/api/v1/auth/register",
                json={"name": "Alice", "email": "alice.jwt@example.com", "password": "x" * 73},
            )
            assert long_pw.status_code == 422

            # Extra fields forbidden
            extra_field = client.post(
                "/api/v1/auth/register",
                json={
                    "name": "Alice JWT",
                    "fullName": "Alice JWT",
                    "email": "alice.jwt@example.com",
                    "password": "StrongPassword!123",
                },
            )
            assert extra_field.status_code == 422

            # Valid registration & duplicate rejection
            reg_alice = client.post(
                "/api/v1/auth/register",
                json={
                    "name": "Alice JWT",
                    "email": "Alice.JWT@example.com",
                    "password": "StrongPassword!123",
                },
            )
            assert reg_alice.status_code == 201
            alice_body = reg_alice.json()
            assert alice_body["email"] == "alice.jwt@example.com"
            assert "password_hash" not in alice_body

            dup_alice = client.post(
                "/api/v1/auth/register",
                json={
                    "name": "Alice Two",
                    "email": "alice.jwt@example.com",
                    "password": "StrongPassword!123",
                },
            )
            assert dup_alice.status_code == 409

            # Verify stored password is bcrypt-hashed, never plaintext
            db = session_factory()
            try:
                user_row = db.query(User).filter(User.email == "alice.jwt@example.com").one()
                assert user_row.password_hash != "StrongPassword!123"
                assert user_row.password_hash.startswith("$2")
            finally:
                db.close()

            # Wrong password rejected (401)
            bad_login = client.post(
                "/api/v1/auth/login",
                json={"email": "alice.jwt@example.com", "password": "WrongPassword!"},
            )
            assert bad_login.status_code == 401

            # Successful login issues Bearer JWT
            login_res = client.post(
                "/api/v1/auth/login",
                json={"email": "alice.jwt@example.com", "password": "StrongPassword!123"},
            )
            assert login_res.status_code == 200
            token_data = login_res.json()
            assert token_data["token_type"] == "bearer"
            assert token_data["expires_in"] > 0
            alice_token = token_data["access_token"]
            alice_headers = {"Authorization": f"Bearer {alice_token}"}

            # Missing, malformed, wrong-type, and expired tokens fail closed (401)
            assert client.get("/api/v1/auth/me").status_code == 401
            assert client.get("/api/v1/users/me", headers={"Authorization": "Bearer bad.jwt"}).status_code == 401

            expired_token = jwt.encode(
                {
                    "sub": str(alice_body["id"]),
                    "type": "access",
                    "iat": int((datetime.now(timezone.utc) - timedelta(hours=2)).timestamp()),
                    "exp": int((datetime.now(timezone.utc) - timedelta(minutes=5)).timestamp()),
                },
                _TEST_JWT_SECRET,
                algorithm=settings.jwt_algorithm,
            )
            assert (
                client.get(
                    "/api/v1/auth/me",
                    headers={"Authorization": f"Bearer {expired_token}"},
                ).status_code
                == 401
            )

            # Profile retrieval and update via real Bearer JWT
            me_res = client.get("/api/v1/auth/me", headers=alice_headers)
            assert me_res.status_code == 200
            assert me_res.json()["email"] == "alice.jwt@example.com"
            assert "password_hash" not in me_res.json()

            upd_res = client.put(
                "/api/v1/auth/me",
                headers=alice_headers,
                json={"name": "Alice Updated"},
            )
            assert upd_res.status_code == 200
            assert upd_res.json()["name"] == "Alice Updated"

            # Register Bob and verify cross-user closet isolation with real JWTs
            client.post(
                "/api/v1/auth/register",
                json={
                    "name": "Bob JWT",
                    "email": "bob.jwt@example.com",
                    "password": "BobStrongPassword!1",
                },
            )
            bob_login = client.post(
                "/api/v1/auth/login",
                json={"email": "bob.jwt@example.com", "password": "BobStrongPassword!1"},
            )
            bob_headers = {"Authorization": f"Bearer {bob_login.json()['access_token']}"}

            alice_item = client.post(
                "/api/v1/closet",
                headers=alice_headers,
                json={"name": "Alice Silk Scarf", "category": "accessory"},
            )
            assert alice_item.status_code == 201
            item_id = alice_item.json()["id"]

            assert client.get(f"/api/v1/closet/{item_id}", headers=bob_headers).status_code == 404

            # Logout is stateless and confirms client discard semantics
            logout_res = client.post("/api/v1/auth/logout", headers=alice_headers)
            assert logout_res.status_code == 200
            assert "Discard" in logout_res.json()["message"]

            # Inactive user rejected (403)
            db = session_factory()
            try:
                with transaction_scope(db):
                    user_row = db.query(User).filter(User.email == "alice.jwt@example.com").one()
                    user_row.is_active = False
            finally:
                db.close()

            assert client.get("/api/v1/auth/me", headers=alice_headers).status_code == 403
    finally:
        engine.dispose()
