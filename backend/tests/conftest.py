"""Shared Pytest fixtures using isolated temporary SQLite databases."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

import pytest
from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

import app.db.model_registry  # noqa: F401 - ensures all 19 models register on Base.metadata
from app.database import create_db_engine, create_session_factory
from app.db.base import Base


@pytest.fixture()
def temp_db_path(tmp_path: Path) -> Path:
    """Return an isolated temporary SQLite file path for a test."""
    return tmp_path / "test_stylesense.db"


@pytest.fixture()
def test_engine(temp_db_path: Path) -> Generator[Engine, None, None]:
    """Create and dispose an isolated SQLite engine for testing."""
    db_url = f"sqlite:///{temp_db_path.as_posix()}"
    engine = create_db_engine(
        db_url,
        echo=False,
        busy_timeout_ms=5000,
        enable_wal=True,
    )
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture()
def test_session_factory(test_engine: Engine) -> sessionmaker[Session]:
    """Return a session factory bound to the isolated test engine."""
    return create_session_factory(test_engine)


@pytest.fixture()
def db_session(test_session_factory: sessionmaker[Session]) -> Generator[Session, None, None]:
    """Provide an isolated SQLAlchemy session that always rolls back and closes."""
    session = test_session_factory()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


@pytest.fixture()
def schema_engine(test_engine: Engine) -> Generator[Engine, None, None]:
    """Provide an isolated temporary SQLite engine populated with all 19 tables."""
    Base.metadata.create_all(bind=test_engine)
    yield test_engine


@pytest.fixture()
def schema_session(schema_engine: Engine) -> Generator[Session, None, None]:
    """Provide an isolated session bound to ``schema_engine``."""
    session_factory = create_session_factory(schema_engine)
    session = session_factory()
    try:
        yield session
    finally:
        session.rollback()
        session.close()
