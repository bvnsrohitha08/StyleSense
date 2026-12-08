"""Focused Phase 7 tests for production configuration, security headers, logging, and health."""

from __future__ import annotations

import logging
from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from app.config import Settings
from app.main import create_app
from app.modules.auth import auth_service
from app.utils.api_error import APIError
from app.utils.logger import SensitiveDataFilter


def test_production_config_rejects_insecure_settings(tmp_path: Path) -> None:
    """Production validation fails fast on placeholder/short JWT keys, wildcard CORS, or memory DB."""
    db_file = (tmp_path / "prod.db").as_posix()

    # Placeholder JWT secret rejected
    placeholder_cfg = Settings(
        _env_file=None,
        APP_ENV="production",
        JWT_SECRET_KEY="replace-with-a-secure-random-secret-key",
        DATABASE_URL=f"sqlite:///{db_file}",
        CORS_ORIGINS="https://stylesense.example",
    )
    with pytest.raises(ValueError, match="JWT_SECRET_KEY"):
        placeholder_cfg.validate_production_config()

    # Short JWT secret rejected
    short_cfg = Settings(
        _env_file=None,
        APP_ENV="production",
        JWT_SECRET_KEY="too-short",
        DATABASE_URL=f"sqlite:///{db_file}",
        CORS_ORIGINS="https://stylesense.example",
    )
    with pytest.raises(ValueError, match="JWT_SECRET_KEY"):
        short_cfg.validate_production_config()

    # Wildcard CORS rejected
    wildcard_cors_cfg = Settings(
        _env_file=None,
        APP_ENV="production",
        JWT_SECRET_KEY="a" * 40,
        DATABASE_URL=f"sqlite:///{db_file}",
        CORS_ORIGINS="*",
    )
    with pytest.raises(ValueError, match="CORS_ORIGINS"):
        wildcard_cors_cfg.validate_production_config()

    # In-memory SQLite rejected
    memory_db_cfg = Settings(
        _env_file=None,
        APP_ENV="production",
        JWT_SECRET_KEY="a" * 40,
        DATABASE_URL="sqlite:///:memory:",
        CORS_ORIGINS="https://stylesense.example",
    )
    with pytest.raises(ValueError, match="DATABASE_URL"):
        memory_db_cfg.validate_production_config()

    # Localhost / loopback / missing non-local FRONTEND_BASE_URL rejected in production
    for bad_frontend in ("http://localhost:5173", "http://127.0.0.1:5173", "http://[::1]:5173", ""):
        bad_frontend_cfg = Settings(
            _env_file=None,
            APP_ENV="production",
            JWT_SECRET_KEY="a" * 40,
            DATABASE_URL=f"sqlite:///{db_file}",
            CORS_ORIGINS="http://localhost:5173",
            FRONTEND_BASE_URL=bad_frontend,
        )
        with pytest.raises(ValueError, match="FRONTEND_BASE_URL|localhost"):
            bad_frontend_cfg.validate_production_config()


def test_production_app_hides_docs_adds_security_headers_and_serves_health(tmp_path: Path) -> None:
    """Production app disables docs by default, sets security headers, and serves health probes."""
    db_file = (tmp_path / "prod_app.db").as_posix()
    prod_settings = Settings(
        _env_file=None,
        APP_ENV="production",
        JWT_SECRET_KEY="p" * 48,
        DATABASE_URL=f"sqlite:///{db_file}",
        CORS_ORIGINS="https://app.stylesense.example",
        AI_API_KEY="",
    )
    prod_app = create_app(prod_settings)
    with TestClient(prod_app) as client:
        health_res = client.get("/health")
        assert health_res.status_code == 200
        assert health_res.json()["status"] == "ok"
        assert health_res.headers["X-Content-Type-Options"] == "nosniff"
        assert health_res.headers["X-Frame-Options"] == "DENY"
        assert health_res.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
        assert "Strict-Transport-Security" in health_res.headers

        assert client.get("/docs").status_code == 404
        assert client.get("/redoc").status_code == 404
        assert client.get("/openapi.json").status_code == 404

    docs_enabled_settings = Settings(
        _env_file=None,
        APP_ENV="production",
        ENABLE_DOCS=True,
        JWT_SECRET_KEY="p" * 48,
        DATABASE_URL=f"sqlite:///{db_file}",
        CORS_ORIGINS="https://app.stylesense.example",
    )
    docs_app = create_app(docs_enabled_settings)
    with TestClient(docs_app) as client:
        assert client.get("/openapi.json").status_code == 200


def test_auth_rejects_placeholder_jwt_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    """JWT issuance and decoding reject placeholder secrets."""
    bad_settings = Settings(
        _env_file=None,
        APP_ENV="development",
        JWT_SECRET_KEY="replace-with-a-secure-random-secret-key",
    )
    monkeypatch.setattr(auth_service, "settings", bad_settings)

    with pytest.raises(APIError) as exc_info:
        auth_service.create_access_token(1)
    assert exc_info.value.status_code == 500

    with pytest.raises(auth_service.TokenValidationError):
        auth_service.decode_access_token("fake.jwt.token")


def test_sensitive_data_log_filter_redacts_secrets() -> None:
    """Logging filter redacts Bearer tokens and inline secret assignments."""
    log_filter = SensitiveDataFilter()
    record = logging.LogRecord(
        name="stylesense.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="Auth header Bearer eyJhbGciOiJIUzI1NiJ9.abc password=supersecret api_key=gsk_12345",
        args=(),
        exc_info=None,
    )
    assert log_filter.filter(record) is True
    rendered = record.getMessage()
    assert "eyJhbGciOiJIUzI1NiJ9" not in rendered
    assert "supersecret" not in rendered
    assert "gsk_12345" not in rendered
    assert "[REDACTED]" in rendered
