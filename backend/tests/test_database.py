"""Tests for the Phase 1 SQLite3 database foundation."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest
from sqlalchemy import Engine, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

import app.dependencies as dependencies_module
from app.config import BACKEND_DIR, Settings, resolve_sqlite_database_url
from app.database import verify_database_connection
from app.db.base import Base


def test_database_connection(test_engine: Engine, temp_db_path: Path) -> None:
    """Test engine connects and creates the temporary SQLite file."""
    assert verify_database_connection(test_engine) is True
    assert temp_db_path.exists()


def test_select_one_execution(test_engine: Engine, db_session: Session) -> None:
    """SELECT 1 succeeds on both raw connection and ORM session."""
    with test_engine.connect() as conn:
        assert conn.execute(text("SELECT 1")).scalar_one() == 1

    assert db_session.execute(text("SELECT 1")).scalar_one() == 1


def test_sqlite_pragmas_enabled(test_engine: Engine) -> None:
    """Foreign keys, WAL journal mode, and 5000ms busy timeout are active."""
    with test_engine.connect() as conn:
        assert conn.execute(text("PRAGMA foreign_keys")).scalar_one() == 1
        assert str(conn.execute(text("PRAGMA journal_mode")).scalar_one()).lower() == "wal"
        assert conn.execute(text("PRAGMA busy_timeout")).scalar_one() == 5000


def test_session_creation_and_closure(
    monkeypatch: pytest.MonkeyPatch,
    test_session_factory: sessionmaker[Session],
) -> None:
    """get_db() yields an open Session and closes it on completion."""
    monkeypatch.setattr(dependencies_module, "SessionLocal", test_session_factory)

    closed_flags: list[bool] = []
    gen = dependencies_module.get_db()
    session = next(gen)
    assert isinstance(session, Session)
    assert session.execute(text("SELECT 1")).scalar_one() == 1

    original_close = session.close

    def _tracked_close() -> None:
        closed_flags.append(True)
        original_close()

    monkeypatch.setattr(session, "close", _tracked_close)

    with pytest.raises(StopIteration):
        next(gen)

    assert closed_flags == [True]


def test_foreign_key_enforcement(test_engine: Engine, db_session: Session) -> None:
    """SQLite rejects child rows referencing non-existent parent rows."""
    with test_engine.begin() as conn:
        conn.execute(
            text(
                "CREATE TABLE temp_parents ("
                "id INTEGER PRIMARY KEY, "
                "name TEXT NOT NULL)"
            )
        )
        conn.execute(
            text(
                "CREATE TABLE temp_children ("
                "id INTEGER PRIMARY KEY, "
                "parent_id INTEGER NOT NULL, "
                "FOREIGN KEY(parent_id) REFERENCES temp_parents(id))"
            )
        )

    with pytest.raises(IntegrityError):
        db_session.execute(
            text("INSERT INTO temp_children (id, parent_id) VALUES (1, 999)")
        )
        db_session.commit()

    db_session.rollback()

    db_session.execute(text("INSERT INTO temp_parents (id, name) VALUES (1, 'valid')"))
    db_session.execute(text("INSERT INTO temp_children (id, parent_id) VALUES (1, 1)"))
    db_session.commit()

    count = db_session.execute(text("SELECT COUNT(*) FROM temp_children")).scalar_one()
    assert count == 1


def test_transaction_rollback_on_failure(
    monkeypatch: pytest.MonkeyPatch,
    test_engine: Engine,
    test_session_factory: sessionmaker[Session],
) -> None:
    """Exceptions inside get_db() roll back uncommitted work and close the session."""
    with test_engine.begin() as conn:
        conn.execute(text("CREATE TABLE temp_items (id INTEGER PRIMARY KEY, label TEXT NOT NULL)"))

    monkeypatch.setattr(dependencies_module, "SessionLocal", test_session_factory)

    gen = dependencies_module.get_db()
    session = next(gen)
    session.execute(text("INSERT INTO temp_items (id, label) VALUES (1, 'should_rollback')"))

    with pytest.raises(RuntimeError, match="simulated failure"):
        gen.throw(RuntimeError("simulated failure"))

    with test_engine.connect() as verify_conn:
        row_count = verify_conn.execute(text("SELECT COUNT(*) FROM temp_items")).scalar_one()
        assert row_count == 0


def test_database_path_resolution(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Relative SQLite URLs resolve against backend/ regardless of CWD."""
    monkeypatch.chdir(tmp_path)

    custom_settings = Settings(
        DATABASE_URL="sqlite:///./data/database/stylesense.db",
    )
    expected_dev_path = (BACKEND_DIR / "data" / "database" / "stylesense.db").resolve()
    assert custom_settings.database_path == expected_dev_path
    assert custom_settings.resolved_database_url == f"sqlite:///{expected_dev_path.as_posix()}"

    normalized_url, resolved_path = resolve_sqlite_database_url(
        "sqlite:///./nested/subdir/custom_test.db",
        base_dir=tmp_path,
        create_parent=True,
    )
    assert resolved_path == (tmp_path / "nested" / "subdir" / "custom_test.db").resolve()
    assert resolved_path.parent.exists()
    assert normalized_url == f"sqlite:///{resolved_path.as_posix()}"


def test_temporary_database_isolation(
    test_engine: Engine,
    temp_db_path: Path,
) -> None:
    """Test engine is isolated from the development database file."""
    dev_settings = Settings(DATABASE_URL="sqlite:///./data/database/stylesense.db")
    assert dev_settings.database_path is not None
    assert temp_db_path.resolve() != dev_settings.database_path.resolve()
    assert Path(str(test_engine.url.database)).resolve() == temp_db_path.resolve()

    marker_table = "isolation_test_marker_only"
    with test_engine.begin() as conn:
        conn.execute(text(f"CREATE TABLE {marker_table} (id INTEGER PRIMARY KEY)"))

    if dev_settings.database_path.exists():
        ro_conn = sqlite3.connect(f"file:{dev_settings.database_path.as_posix()}?mode=ro", uri=True)
        try:
            tables = {
                row[0]
                for row in ro_conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            }
            assert marker_table not in tables
        finally:
            ro_conn.close()


def test_base_naming_conventions() -> None:
    """Shared Base defines Alembic-ready constraint naming conventions."""
    assert "fk" in Base.metadata.naming_convention
    assert "pk" in Base.metadata.naming_convention
    assert "uq" in Base.metadata.naming_convention
