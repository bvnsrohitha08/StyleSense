"""Comprehensive isolated tests for Phase 19.R.1 Password Recovery & Session Invalidation."""

from __future__ import annotations

from collections.abc import Generator
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
import httpx
import jwt
import pytest
from sqlalchemy import select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import BACKEND_DIR, settings
from app.database import create_db_engine, create_session_factory
from app.dependencies import get_db
from app.main import create_app
from app.modules.auth.models import User
from app.modules.auth.repository import (
    clear_password_reset_token,
    consume_password_reset_token,
    set_password_reset_token,
)
from app.modules.closet.models import ClothingItem
from app.modules.closet.repository import create_clothing_item
from app.services import email_service as email_module
from app.services.database_service import transaction_scope
from app.services.email_service import (
    EmailInvocationError,
    EmailSendResult,
    TransactionalEmailService,
)
from app.utils.rate_limit import SlidingWindowRateLimiter, auth_recovery_rate_limiter


_TEST_JWT_SECRET = "stylesense-test-only-password-recovery-jwt-key-32-chars"


@pytest.fixture(autouse=True)
def _isolated_test_jwt_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    """Configure a deterministic non-production JWT secret independent of local .env."""
    monkeypatch.setattr(settings, "jwt_secret_key", _TEST_JWT_SECRET)


@pytest.fixture(autouse=True)
def _reset_rate_limiter() -> Generator[None, None, None]:
    auth_recovery_rate_limiter.clear()
    yield
    auth_recovery_rate_limiter.clear()


def _setup_recovery_env(
    tmp_path: Path,
) -> tuple[TestClient, sessionmaker[Session], Engine]:
    temp_db = tmp_path / "recovery_test.db"
    alembic_cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    alembic_cfg.set_main_option("sqlalchemy.url", f"sqlite:///{temp_db.as_posix()}")
    command.upgrade(alembic_cfg, "head")

    engine = create_db_engine(f"sqlite:///{temp_db.as_posix()}", enable_wal=False)
    session_factory = create_session_factory(engine)
    app = create_app()

    def override_get_db() -> Generator[Session, None, None]:
        db_sess = session_factory()
        try:
            yield db_sess
        finally:
            db_sess.close()

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app), session_factory, engine


class _FakeMailer:
    def __init__(self, *, configured: bool = True, fail: bool = False) -> None:
        self._configured = configured
        self._fail = fail
        self.sent_calls: list[dict[str, object]] = []

    def is_configured(self) -> bool:
        return self._configured

    def send_password_reset_email(
        self,
        *,
        to_email: str,
        reset_url: str,
        expires_in_minutes: int,
        recipient_name: str | None = None,
    ) -> EmailSendResult:
        if self._fail:
            raise EmailInvocationError("Upstream provider rejected payload.")
        self.sent_calls.append(
            {
                "to_email": to_email,
                "reset_url": reset_url,
                "expires_in_minutes": expires_in_minutes,
                "recipient_name": recipient_name,
            }
        )
        return EmailSendResult(provider="brevo", message_id="<fake-msg-01@brevo>")


def test_transactional_email_service_brevo_https_mock() -> None:
    captured: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["api_key"] = request.headers.get("api-key")
        captured["body"] = json.loads(request.content.decode("utf-8"))
        return httpx.Response(201, json={"messageId": "<brevo-123>"})

    transport = httpx.MockTransport(handler)
    with httpx.Client(transport=transport) as http_client:
        svc = TransactionalEmailService(
            provider="brevo",
            api_key="xkeysib-dummy-test-key",
            from_address="noreply@example.org",
            from_name="StyleSense",
            http_client=http_client,
        )
        assert svc.is_configured() is True
        res = svc.send_password_reset_email(
            to_email="user@example.org",
            reset_url="https://style-sense-seven.vercel.app/reset-password?token=abc123",
            expires_in_minutes=20,
            recipient_name="Asha",
        )

    assert res.provider == "brevo"
    assert res.message_id == "<brevo-123>"
    assert captured["url"] == "https://api.brevo.com/v3/smtp/email"
    assert captured["api_key"] == "xkeysib-dummy-test-key"
    body = captured["body"]
    assert isinstance(body, dict)
    assert body["subject"] == "Reset your StyleSense password"
    assert "Reset My Password" in body["htmlContent"]
    assert "20 minutes" in body["htmlContent"]
    assert "https://style-sense-seven.vercel.app/reset-password?token=abc123" in body["textContent"]


def test_full_password_recovery_security_and_session_invalidation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client, session_factory, engine = _setup_recovery_env(tmp_path)
    fake_mailer = _FakeMailer()
    monkeypatch.setattr("app.modules.auth.auth_service.get_email_service", lambda: fake_mailer)
    monkeypatch.setattr(settings, "frontend_base_url", "https://style-sense-seven.vercel.app")

    try:
        # 1. Register & login existing user + add wardrobe item to confirm data preservation
        reg = client.post(
            "/api/v1/auth/register",
            json={
                "name": "Maya Kapoor",
                "email": "maya.recover@stylesense.test",
                "password": "OldPassword123!",
            },
        )
        assert reg.status_code == 201
        user_id = reg.json()["id"]

        login_old = client.post(
            "/api/v1/auth/login",
            json={"email": "maya.recover@stylesense.test", "password": "OldPassword123!"},
        )
        assert login_old.status_code == 200
        old_token = login_old.json()["access_token"]
        assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {old_token}"}).status_code == 200

        db = session_factory()
        try:
            with transaction_scope(db):
                create_clothing_item(
                    db,
                    user_id,
                    name="Sage Silk Blazer",
                    category="outerwear",
                    color="Sage",
                    fabric="silk",
                )
        finally:
            db.close()

        # 2. Forgot password for unknown email vs existing user returns identical generic response
        unknown_res = client.post(
            "/api/v1/auth/forgot-password",
            json={"email": "nobody@stylesense.test"},
        )
        known_res = client.post(
            "/api/v1/auth/forgot-password",
            json={"email": "MAYA.RECOVER@stylesense.test"},
        )
        assert unknown_res.status_code == 200
        assert known_res.status_code == 200
        assert unknown_res.json() == known_res.json()
        assert "token" not in str(known_res.json()).lower()
        assert len(fake_mailer.sent_calls) == 1

        # Verify production reset URL and hashed DB storage (never plaintext token)
        reset_url_1 = str(fake_mailer.sent_calls[0]["reset_url"])
        parsed_1 = urlparse(reset_url_1)
        assert parsed_1.scheme == "https"
        assert parsed_1.netloc == "style-sense-seven.vercel.app"
        assert parsed_1.path == "/reset-password"
        raw_token_1 = parse_qs(parsed_1.query)["token"][0]
        assert len(raw_token_1) >= 32

        db2 = session_factory()
        try:
            user_row = db2.get(User, user_id)
            assert user_row is not None
            expected_hash_1 = hashlib.sha256(raw_token_1.encode("utf-8")).hexdigest()
            assert user_row.password_reset_token_hash == expected_hash_1
            assert user_row.password_reset_token_hash != raw_token_1
        finally:
            db2.close()

        # 3. Requesting a second token invalidates the first token
        res_2 = client.post(
            "/api/v1/auth/forgot-password",
            json={"email": "maya.recover@stylesense.test"},
        )
        assert res_2.status_code == 200
        raw_token_2 = parse_qs(urlparse(str(fake_mailer.sent_calls[1]["reset_url"])).query)["token"][0]
        assert raw_token_2 != raw_token_1

        stale_try = client.post(
            "/api/v1/auth/reset-password",
            json={"token": raw_token_1, "password": "NewPassword456!", "confirm_password": "NewPassword456!"},
        )
        assert stale_try.status_code == 400

        # 4. Password confirmation & validation errors
        mismatch_try = client.post(
            "/api/v1/auth/reset-password",
            json={"token": raw_token_2, "password": "NewPassword456!", "confirm_password": "Different999!"},
        )
        assert mismatch_try.status_code == 422

        weak_try = client.post(
            "/api/v1/auth/reset-password",
            json={"token": raw_token_2, "password": "short", "confirm_password": "short"},
        )
        assert weak_try.status_code == 422

        # 5. Successful password reset
        reset_ok = client.post(
            "/api/v1/auth/reset-password",
            json={"token": raw_token_2, "password": "NewPassword456!", "confirm_password": "NewPassword456!"},
        )
        assert reset_ok.status_code == 200

        # Single-use enforcement: reusing token_2 fails cleanly
        reuse_try = client.post(
            "/api/v1/auth/reset-password",
            json={"token": raw_token_2, "password": "AnotherPassword789!", "confirm_password": "AnotherPassword789!"},
        )
        assert reuse_try.status_code == 400

        # Old password rejected, new password succeeds, pre-reset session token invalidated
        assert client.post(
            "/api/v1/auth/login",
            json={"email": "maya.recover@stylesense.test", "password": "OldPassword123!"},
        ).status_code == 401
        assert client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {old_token}"},
        ).status_code == 401

        login_new = client.post(
            "/api/v1/auth/login",
            json={"email": "maya.recover@stylesense.test", "password": "NewPassword456!"},
        )
        assert login_new.status_code == 200
        new_token = login_new.json()["access_token"]
        me_res = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {new_token}"})
        assert me_res.status_code == 200
        assert me_res.json()["id"] == user_id

        # Existing wardrobe data preserved intact
        db3 = session_factory()
        try:
            closet_rows = list(
                db3.scalars(select(ClothingItem).where(ClothingItem.user_id == user_id)).all()
            )
            assert len(closet_rows) == 1
            assert closet_rows[0].name == "Sage Silk Blazer"
        finally:
            db3.close()
    finally:
        engine.dispose()


def test_expired_token_and_provider_errors_and_rate_limiting(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client, session_factory, engine = _setup_recovery_env(tmp_path)
    try:
        reg = client.post(
            "/api/v1/auth/register",
            json={"name": "Rate Tester", "email": "rate@stylesense.test", "password": "Password123!"},
        )
        assert reg.status_code == 201
        user_id = reg.json()["id"]

        # Unconfigured email provider returns 503 identically for existing and non-existing accounts
        monkeypatch.setattr("app.modules.auth.auth_service.get_email_service", lambda: _FakeMailer(configured=False))
        r_known = client.post("/api/v1/auth/forgot-password", json={"email": "rate@stylesense.test"})
        r_unknown = client.post("/api/v1/auth/forgot-password", json={"email": "ghost@stylesense.test"})
        assert r_known.status_code == 503
        assert r_unknown.status_code == 503
        assert r_known.json() == r_unknown.json()

        # Account-specific provider HTTP failure must return identical 200 generic response
        # (zero account enumeration) and clear the unconsumed token.
        monkeypatch.setattr("app.modules.auth.auth_service.get_email_service", lambda: _FakeMailer(configured=True, fail=True))
        r_fail = client.post("/api/v1/auth/forgot-password", json={"email": "rate@stylesense.test"})
        r_unknown_ok = client.post("/api/v1/auth/forgot-password", json={"email": "ghost-after@stylesense.test"})
        assert r_fail.status_code == 200
        assert r_unknown_ok.status_code == 200
        assert r_fail.json() == r_unknown_ok.json()
        db = session_factory()
        try:
            u = db.get(User, user_id)
            assert u is not None
            assert u.password_reset_token_hash is None
        finally:
            db.close()

        # Expired token rejection
        fake_mailer = _FakeMailer()
        monkeypatch.setattr("app.modules.auth.auth_service.get_email_service", lambda: fake_mailer)
        assert client.post("/api/v1/auth/forgot-password", json={"email": "rate@stylesense.test"}).status_code == 200
        exp_token = parse_qs(urlparse(str(fake_mailer.sent_calls[-1]["reset_url"])).query)["token"][0]
        db2 = session_factory()
        try:
            with transaction_scope(db2):
                u = db2.get(User, user_id)
                assert u is not None
                u.password_reset_expires_at = (
                    datetime.now(timezone.utc) - timedelta(minutes=5)
                ).replace(tzinfo=None)
        finally:
            db2.close()
        assert client.post(
            "/api/v1/auth/reset-password",
            json={"token": exp_token, "password": "BrandNewPassword123!"},
        ).status_code == 400

        # Invalid malformed token rejection
        assert client.post(
            "/api/v1/auth/reset-password",
            json={"token": "not-a-real-reset-token-123456", "password": "BrandNewPassword123!"},
        ).status_code == 400

        # Concurrent token consumption check: exactly 1 succeeds
        auth_recovery_rate_limiter.clear()
        assert client.post("/api/v1/auth/forgot-password", json={"email": "rate@stylesense.test"}).status_code == 200
        race_token = parse_qs(urlparse(str(fake_mailer.sent_calls[-1]["reset_url"])).query)["token"][0]
        race_hash = hashlib.sha256(race_token.encode("utf-8")).hexdigest()
        now_naive = datetime.now(timezone.utc).replace(tzinfo=None)

        def _try_consume() -> bool:
            s = session_factory()
            try:
                with transaction_scope(s):
                    return consume_password_reset_token(
                        s,
                        token_hash=race_hash,
                        new_password_hash="concurrent-hashed-pw",
                        now_utc_naive=now_naive,
                    )
            finally:
                s.close()

        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(lambda _: _try_consume(), range(2)))
        assert outcomes.count(True) == 1
        assert outcomes.count(False) == 1

        # Rate limiting (> 5 requests within 15 minutes returns 429)
        auth_recovery_rate_limiter.clear()
        statuses = [
            client.post("/api/v1/auth/forgot-password", json={"email": "rate@stylesense.test"}).status_code
            for _ in range(6)
        ]
        assert statuses[:5] == [200, 200, 200, 200, 200]
        assert statuses[5] == 429
    finally:
        engine.dispose()


def test_legacy_jwt_invalidation_conditional_clear_and_bounded_rate_limiter(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client, session_factory, engine = _setup_recovery_env(tmp_path)
    fake_mailer = _FakeMailer()
    monkeypatch.setattr("app.modules.auth.auth_service.get_email_service", lambda: fake_mailer)
    try:
        reg = client.post(
            "/api/v1/auth/register",
            json={"name": "Legacy Tester", "email": "legacy@stylesense.test", "password": "LegacyPassword1!"},
        )
        assert reg.status_code == 201
        user_id = reg.json()["id"]

        # Legacy JWT without "tv" claim works before password reset
        now = datetime.now(timezone.utc)
        legacy_token = jwt.encode(
            {
                "sub": str(user_id),
                "type": "access",
                "iat": int(now.timestamp()),
                "exp": int((now + timedelta(minutes=30)).timestamp()),
            },
            settings.jwt_secret_key,
            algorithm=settings.jwt_algorithm,
        )
        assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {legacy_token}"}).status_code == 200

        # Conditional clear guard: failed slower Request A must not wipe newer Request B token
        db = session_factory()
        try:
            exp = (datetime.now(timezone.utc) + timedelta(minutes=20)).replace(tzinfo=None)
            hash_a = hashlib.sha256(b"token_A").hexdigest()
            hash_b = hashlib.sha256(b"token_B").hexdigest()
            with transaction_scope(db):
                set_password_reset_token(db, user_id, token_hash=hash_b, expires_at=exp)
                cleared = clear_password_reset_token(db, user_id, expected_token_hash=hash_a)
                assert cleared is False
                user_row = db.get(User, user_id)
                assert user_row is not None
                assert user_row.password_reset_token_hash == hash_b
        finally:
            db.close()

        # Perform password reset -> legacy JWT without "tv" must now be rejected with 401
        assert client.post("/api/v1/auth/forgot-password", json={"email": "legacy@stylesense.test"}).status_code == 200
        reset_tok = parse_qs(urlparse(str(fake_mailer.sent_calls[-1]["reset_url"])).query)["token"][0]
        assert client.post(
            "/api/v1/auth/reset-password",
            json={"token": reset_tok, "password": "NewLegacyPassword2!"},
        ).status_code == 200
        assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {legacy_token}"}).status_code == 401

        # Malformed "tv" claims must be rejected with 401 (never fall back to tv=1 or raise 500)
        for bad_tv in ("abc", 0, -2, True, None, 1.5):
            bad_tv_token = jwt.encode(
                {
                    "sub": str(user_id),
                    "tv": bad_tv,
                    "type": "access",
                    "iat": int(now.timestamp()),
                    "exp": int((now + timedelta(minutes=30)).timestamp()),
                },
                settings.jwt_secret_key,
                algorithm=settings.jwt_algorithm,
            )
            bad_res = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {bad_tv_token}"})
            assert bad_res.status_code == 401

        # Bounded rate limiter caps key cardinality safely
        bounded = SlidingWindowRateLimiter(max_keys=100)
        for idx in range(250):
            assert bounded.allow(f"ip-{idx}", max_requests=2, window_seconds=60) is True
        assert len(bounded._buckets) <= 100

        # Non-production ignores spoofed X-Forwarded-For headers (uses direct peer IP)
        auth_recovery_rate_limiter.clear()
        for idx in range(5):
            r = client.post(
                "/api/v1/auth/forgot-password",
                headers={"X-Forwarded-For": f"198.51.100.{idx}"},
                json={"email": f"direct{idx}@stylesense.test"},
            )
            assert r.status_code == 200
        direct_blocked = client.post(
            "/api/v1/auth/forgot-password",
            headers={"X-Forwarded-For": "198.51.100.99"},
            json={"email": "direct99@stylesense.test"},
        )
        assert direct_blocked.status_code == 429

        # In production (Render proxy), forged leftmost X-Forwarded-For IP cannot bypass rightmost proxy IP throttling
        monkeypatch.setattr(settings, "app_env", "production")
        monkeypatch.setattr(settings, "frontend_base_url", "https://style-sense-seven.vercel.app")
        auth_recovery_rate_limiter.clear()
        for idx in range(5):
            r = client.post(
                "/api/v1/auth/forgot-password",
                headers={"X-Forwarded-For": f"10.0.0.{idx}, 203.0.113.99"},
                json={"email": f"unique{idx}@stylesense.test"},
            )
            assert r.status_code == 200
        blocked = client.post(
            "/api/v1/auth/forgot-password",
            headers={"X-Forwarded-For": "10.0.0.99, 203.0.113.99"},
            json={"email": "unique99@stylesense.test"},
        )
        assert blocked.status_code == 429

        # Production rejects localhost/loopback or unconfigured frontend origin before user lookup
        for invalid_origin in (
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://[::1]:5173",
            "",
        ):
            monkeypatch.setattr(settings, "frontend_base_url", invalid_origin)
            monkeypatch.setattr(settings, "cors_origins", ["http://localhost:5173"])
            auth_recovery_rate_limiter.clear()
            cfg_res = client.post(
                "/api/v1/auth/forgot-password",
                json={"email": "legacy@stylesense.test"},
            )
            assert cfg_res.status_code == 503
            assert cfg_res.json()["error_code"] == "email_service_unavailable"

        # Production generates trusted public reset URL and preserves local dev localhost behavior
        monkeypatch.setattr(settings, "frontend_base_url", "https://style-sense-seven.vercel.app")
        auth_recovery_rate_limiter.clear()
        fake_mailer.sent_calls.clear()
        prod_res = client.post(
            "/api/v1/auth/forgot-password",
            json={"email": "legacy@stylesense.test"},
        )
        assert prod_res.status_code == 200
        assert len(fake_mailer.sent_calls) == 1
        assert str(fake_mailer.sent_calls[-1]["reset_url"]).startswith(
            "https://style-sense-seven.vercel.app/reset-password?token="
        )

        monkeypatch.setattr(settings, "app_env", "development")
        monkeypatch.setattr(settings, "frontend_base_url", "")
        monkeypatch.setattr(settings, "cors_origins", ["http://localhost:5173"])
        auth_recovery_rate_limiter.clear()
        dev_res = client.post(
            "/api/v1/auth/forgot-password",
            json={"email": "legacy@stylesense.test"},
        )
        assert dev_res.status_code == 200
        assert len(fake_mailer.sent_calls) == 2
        assert str(fake_mailer.sent_calls[-1]["reset_url"]).startswith(
            "http://localhost:5173/reset-password?token="
        )
    finally:
        engine.dispose()
