"""Tests for FastAPI startup, health endpoints, OpenAPI, and DB failure handling."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.config import BACKEND_DIR
from app.database import create_db_engine, create_session_factory
from app.dependencies import get_db
from app.main import create_app


def _make_migrated_client(tmp_path: Path) -> tuple[TestClient, Engine]:
    temp_db = tmp_path / "api_health.db"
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
    return TestClient(app), engine


def test_fastapi_startup_and_health_endpoint(tmp_path: Path) -> None:
    """FastAPI app starts cleanly and /health returns minimal status."""
    client, engine = _make_migrated_client(tmp_path)
    try:
        with client:
            res = client.get("/health")
        assert res.status_code == 200
        body = res.json()
        assert body["status"] == "ok"
        assert body["service"] == "StyleSense API"
        assert "version" in body
    finally:
        engine.dispose()


def test_database_health_endpoint_ok(tmp_path: Path) -> None:
    """/health/database returns 200 and omits paths, env vars, and SQL."""
    client, engine = _make_migrated_client(tmp_path)
    try:
        with client:
            res = client.get("/health/database")
        assert res.status_code == 200
        assert res.json() == {"status": "ok", "database": "connected"}
        assert "stylesense.db" not in res.text
    finally:
        engine.dispose()


def test_database_health_failure_returns_503_without_leaks() -> None:
    """/health/database returns HTTP 503 with safe payload when DB fails."""
    app = create_app()

    class _BrokenSession:
        def execute(self, *_args: object, **_kwargs: object) -> object:
            raise RuntimeError("SECRET_DB_PATH_C:/private/secret.db sqlite error")

    def _broken_db() -> Generator[object, None, None]:
        yield _BrokenSession()

    app.dependency_overrides[get_db] = _broken_db
    try:
        with TestClient(app) as client:
            res = client.get("/health/database")
        assert res.status_code == 503
        assert res.json() == {"status": "unavailable", "database": "unavailable"}
        assert "SECRET_DB_PATH" not in res.text
    finally:
        app.dependency_overrides.clear()


def test_openapi_schema_and_docs_available(tmp_path: Path) -> None:
    """OpenAPI schema, Swagger UI (/docs), and ReDoc (/redoc) are served."""
    client, engine = _make_migrated_client(tmp_path)
    try:
        with client:
            schema_res = client.get("/openapi.json")
            docs_res = client.get("/docs")
            redoc_res = client.get("/redoc")

        assert schema_res.status_code == 200
        schema = schema_res.json()
        assert schema["info"]["title"] == "StyleSense API"
        assert "/health" in schema["paths"]
        assert "/health/database" in schema["paths"]
        assert "/api/v1/products" in schema["paths"]
        assert docs_res.status_code == 200
        assert redoc_res.status_code == 200
    finally:
        engine.dispose()
