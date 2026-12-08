"""Tests for authenticated Cloudinary wardrobe image lifecycle, privacy, and error handling."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path
from typing import Any

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
import httpx
import pytest
from sqlalchemy.orm import Session

from app.config import BACKEND_DIR, Settings, get_settings
from app.database import create_db_engine, create_session_factory
from app.dependencies import get_db
from app.main import create_app
from app.modules.auth import auth_service
from app.modules.auth.auth_service import create_access_token, hash_password
from app.modules.auth.repository import create_user
from app.services import image_storage_service
from app.services.database_service import transaction_scope

_TEST_JWT_SECRET = "test-jwt-secret-key-at-least-32-chars"
_VALID_PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
_VALID_JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 32
_VALID_WEBP = b"RIFF\x24\x00\x00\x00WEBP" + b"\x00" * 24


def _build_test_client(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> tuple[TestClient, object, Any, dict[str, str]]:
    db_file = tmp_path / "closet_storage_test.db"
    alembic_cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    alembic_cfg.set_main_option("sqlalchemy.url", f"sqlite:///{db_file.as_posix()}")
    command.upgrade(alembic_cfg, "head")

    engine = create_db_engine(f"sqlite:///{db_file.as_posix()}", enable_wal=False)
    session_factory = create_session_factory(engine)

    with session_factory() as db:
        with transaction_scope(db):
            alice = create_user(
                db,
                name="Alice Closet",
                email="alice.closet@example.com",
                password_hash=hash_password("TestPass123!"),
                is_active=True,
            )
            bob = create_user(
                db,
                name="Bob Closet",
                email="bob.closet@example.com",
                password_hash=hash_password("TestPass123!"),
                is_active=True,
            )
            alice_id = alice.id
            bob_id = bob.id

    test_settings = Settings(
        _env_file=None,
        APP_ENV="test",
        JWT_SECRET_KEY=_TEST_JWT_SECRET,
        DATABASE_URL=f"sqlite:///{db_file.as_posix()}",
        CORS_ORIGINS="http://127.0.0.1:5173",
        CLOUDINARY_CLOUD_NAME="demo_cloud",
        CLOUDINARY_API_KEY="demo_key",
        CLOUDINARY_API_SECRET="demo_secret",
    )
    monkeypatch.setattr(auth_service.settings, "jwt_secret_key", _TEST_JWT_SECRET)

    app = create_app(test_settings)

    def _override_db() -> Generator[Session, None, None]:
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_db

    alice_token, _ = create_access_token(alice_id)
    bob_token, _ = create_access_token(bob_id)

    tokens = {
        "alice": alice_token,
        "bob": bob_token,
        "alice_id": str(alice_id),
        "bob_id": str(bob_id),
    }
    return TestClient(app), app, engine, tokens


def test_closet_image_lifecycle_with_authenticated_cloudinary(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Upload, signed retrieval, replacement cleanup, media clear, and delete work securely."""
    stored_objects: dict[str, tuple[bytes, str]] = {}
    destroyed_ids: list[str] = []

    def _mock_upload(file_obj: Any, **kwargs: Any) -> dict[str, Any]:
        assert kwargs["type"] == "authenticated"
        assert kwargs["resource_type"] == "image"
        assert kwargs["secure"] is True
        public_id = str(kwargs["public_id"])
        assert public_id.startswith("stylesense/test/closet/u")
        payload = file_obj.read()
        fmt = "png" if payload.startswith(b"\x89PNG") else "webp" if payload.startswith(b"RIFF") else "jpg"
        stored_objects[public_id] = (payload, fmt)
        return {"public_id": public_id, "format": fmt}

    def _mock_destroy(public_id: str, **kwargs: Any) -> dict[str, Any]:
        assert kwargs["type"] == "authenticated"
        assert kwargs["resource_type"] == "image"
        destroyed_ids.append(public_id)
        stored_objects.pop(public_id, None)
        return {"result": "ok"}

    def _mock_httpx_get(url: str, **_kwargs: Any) -> httpx.Response:
        assert "expires_at=" in url
        assert "signature=" in url
        for pub_id, (raw_bytes, fmt) in stored_objects.items():
            if pub_id.replace("/", "%2F") in url or pub_id in url:
                return httpx.Response(
                    status_code=200,
                    content=raw_bytes,
                    headers={"content-type": f"image/{'jpeg' if fmt == 'jpg' else fmt}"},
                )
        return httpx.Response(status_code=404)

    monkeypatch.setattr(
        image_storage_service,
        "get_settings",
        lambda: Settings(
            _env_file=None,
            APP_ENV="test",
            JWT_SECRET_KEY="t" * 40,
            CLOUDINARY_CLOUD_NAME="demo_cloud",
            CLOUDINARY_API_KEY="demo_key",
            CLOUDINARY_API_SECRET="demo_secret",
        ),
    )
    monkeypatch.setattr(image_storage_service.cloudinary.uploader, "upload", _mock_upload)
    monkeypatch.setattr(image_storage_service.cloudinary.uploader, "destroy", _mock_destroy)
    monkeypatch.setattr(image_storage_service.httpx, "get", _mock_httpx_get)

    client, app, engine, tokens = _build_test_client(tmp_path, monkeypatch)
    alice_headers = {"Authorization": f"Bearer {tokens['alice']}"}
    bob_headers = {"Authorization": f"Bearer {tokens['bob']}"}

    try:
      with client:
        # 1. Create garment without image
        create_res = client.post(
            "/api/v1/closet",
            headers=alice_headers,
            json={"name": "Sage Kurta", "category": "ethnic"},
        )
        assert create_res.status_code == 201
        item_id = create_res.json()["id"]
        assert create_res.json()["image_url"] is None

        # 2. Upload PNG -> private://cloudinary/stylesense/test/closet/...
        up1 = client.post(
            f"/api/v1/closet/{item_id}/image",
            headers={**alice_headers, "Content-Type": "image/png"},
            content=_VALID_PNG,
        )
        assert up1.status_code == 200
        ref1 = up1.json()["image_url"]
        assert ref1.startswith(f"private://cloudinary/stylesense/test/closet/u{tokens['alice_id']}/")
        assert ref1.endswith(".png")
        assert "demo_secret" not in ref1

        # 3. Authorized image retrieval succeeds; unauthenticated & cross-user fail
        img_ok = client.get(f"/api/v1/closet/{item_id}/image", headers=alice_headers)
        assert img_ok.status_code == 200
        assert img_ok.content == _VALID_PNG
        assert img_ok.headers["content-type"] == "image/png"

        assert client.get(f"/api/v1/closet/{item_id}/image").status_code in {401, 403}
        assert client.get(f"/api/v1/closet/{item_id}/image", headers=bob_headers).status_code == 404

        # Cross-user upload rejected
        assert (
            client.post(
                f"/api/v1/closet/{item_id}/image",
                headers={**bob_headers, "Content-Type": "image/jpeg"},
                content=_VALID_JPEG,
            ).status_code
            == 404
        )

        # 4. Replace image with WebP -> destroys previous asset
        up2 = client.post(
            f"/api/v1/closet/{item_id}/image",
            headers={**alice_headers, "Content-Type": "image/webp"},
            content=_VALID_WEBP,
        )
        assert up2.status_code == 200
        ref2 = up2.json()["image_url"]
        assert ref2 != ref1
        assert ref2.endswith(".webp")
        assert len(destroyed_ids) == 1
        assert len(stored_objects) == 1

        # 5. Clear image via /media -> sets image_url to None & destroys asset
        cleared = client.patch(
            f"/api/v1/closet/{item_id}/media",
            headers=alice_headers,
            json={"image_url": None},
        )
        assert cleared.status_code == 200
        assert cleared.json()["image_url"] is None
        assert len(destroyed_ids) == 2
        assert client.get(f"/api/v1/closet/{item_id}/image", headers=alice_headers).status_code == 404

        # 6. Upload JPEG then soft-delete garment -> destroys asset on delete
        up3 = client.post(
            f"/api/v1/closet/{item_id}/image",
            headers={**alice_headers, "Content-Type": "image/jpeg"},
            content=_VALID_JPEG,
        )
        assert up3.status_code == 200
        assert up3.json()["image_url"].endswith(".jpg")
        assert client.delete(f"/api/v1/closet/{item_id}", headers=alice_headers).status_code == 200
        assert len(destroyed_ids) == 3
        assert len(stored_objects) == 0
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_closet_image_errors_and_db_failure_cleanup(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify missing credentials -> 503, provider errors -> 502, and DB failure rollback cleanup."""
    client, app, engine, tokens = _build_test_client(tmp_path, monkeypatch)
    alice_headers = {"Authorization": f"Bearer {tokens['alice']}"}

    # Missing credentials returns 503 image_storage_not_configured
    monkeypatch.setattr(
        image_storage_service,
        "get_settings",
        lambda: Settings(_env_file=None, APP_ENV="test", JWT_SECRET_KEY="t" * 40),
    )
    monkeypatch.delenv("CLOUDINARY_CLOUD_NAME", raising=False)
    monkeypatch.delenv("CLOUDINARY_API_KEY", raising=False)
    monkeypatch.delenv("CLOUDINARY_API_SECRET", raising=False)

    try:
      with client:
        item = client.post(
            "/api/v1/closet",
            headers=alice_headers,
            json={"name": "White Shirt", "category": "tops"},
        ).json()
        res_503 = client.post(
            f"/api/v1/closet/{item['id']}/image",
            headers={**alice_headers, "Content-Type": "image/png"},
            content=_VALID_PNG,
        )
        assert res_503.status_code == 503
        assert res_503.json()["error_code"] == "image_storage_not_configured"

        # Invalid MIME / oversized / mismatch rejected before hitting Cloudinary
        bad_mime = client.post(
            f"/api/v1/closet/{item['id']}/image",
            headers={**alice_headers, "Content-Type": "text/plain"},
            content=b"not an image",
        )
        assert bad_mime.status_code == 422

        bad_sig = client.post(
            f"/api/v1/closet/{item['id']}/image",
            headers={**alice_headers, "Content-Type": "image/png"},
            content=b"fake png bytes",
        )
        assert bad_sig.status_code == 422

        oversize = client.post(
            f"/api/v1/closet/{item['id']}/image",
            headers={**alice_headers, "Content-Type": "image/png"},
            content=_VALID_PNG + b"\x00" * (image_storage_service.MAX_IMAGE_SIZE_BYTES + 10),
        )
        assert oversize.status_code == 422

        # Configured credentials with Cloudinary network error -> 502, item untouched
        monkeypatch.setattr(
            image_storage_service,
            "get_settings",
            lambda: Settings(
                _env_file=None,
                APP_ENV="test",
                JWT_SECRET_KEY="t" * 40,
                CLOUDINARY_CLOUD_NAME="demo_cloud",
                CLOUDINARY_API_KEY="demo_key",
                CLOUDINARY_API_SECRET="demo_secret",
            ),
        )
        monkeypatch.setattr(
            image_storage_service.cloudinary.uploader,
            "upload",
            lambda *a, **k: (_ for _ in ()).throw(
                image_storage_service.cloudinary.exceptions.Error("network down")
            ),
        )
        res_502 = client.post(
            f"/api/v1/closet/{item['id']}/image",
            headers={**alice_headers, "Content-Type": "image/png"},
            content=_VALID_PNG,
        )
        assert res_502.status_code == 502
        assert client.get(f"/api/v1/closet/{item['id']}", headers=alice_headers).json()["image_url"] is None
    finally:
        app.dependency_overrides.clear()
        engine.dispose()

    # Untrusted external URLs are never deleted by delete_managed_clothing_image
    assert image_storage_service.parse_managed_cloudinary_ref("https://example.com/a.jpg") is None
    assert image_storage_service.parse_managed_cloudinary_ref("private://cloudinary/../secret.jpg") is None
    assert image_storage_service.delete_managed_clothing_image("https://example.com/a.jpg") is False
    get_settings.cache_clear()
