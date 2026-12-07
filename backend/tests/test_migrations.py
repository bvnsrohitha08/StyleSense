"""Alembic migration lifecycle and metadata parity tests on disposable databases."""

from __future__ import annotations

from pathlib import Path

from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy import inspect

import app.db.model_registry  # noqa: F401
from app.config import BACKEND_DIR
from app.database import create_db_engine
from app.db.base import Base
from tests.test_models import EXPECTED_TABLE_NAMES


def _build_temp_alembic_config(temp_db: Path) -> Config:
    alembic_cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    alembic_cfg.set_main_option("sqlalchemy.url", f"sqlite:///{temp_db.as_posix()}")
    return alembic_cfg


def test_alembic_upgrade_creates_all_expected_tables(tmp_path: Path) -> None:
    """Running `alembic upgrade head` on a fresh temp DB creates all 19 tables."""
    temp_db = tmp_path / "alembic_fresh.db"
    alembic_cfg = _build_temp_alembic_config(temp_db)

    command.upgrade(alembic_cfg, "head")

    engine = create_db_engine(f"sqlite:///{temp_db.as_posix()}", enable_wal=False)
    try:
        tables = set(inspect(engine).get_table_names())
        assert "alembic_version" in tables
        app_tables = tables - {"alembic_version"}
        assert app_tables == EXPECTED_TABLE_NAMES
    finally:
        engine.dispose()


def test_alembic_downgrade_and_reupgrade(tmp_path: Path) -> None:
    """`alembic downgrade base` drops all tables and re-upgrade restores them."""
    temp_db = tmp_path / "alembic_roundtrip.db"
    alembic_cfg = _build_temp_alembic_config(temp_db)

    command.upgrade(alembic_cfg, "head")
    command.downgrade(alembic_cfg, "base")

    engine = create_db_engine(f"sqlite:///{temp_db.as_posix()}", enable_wal=False)
    try:
        tables_after_downgrade = set(inspect(engine).get_table_names())
        assert (tables_after_downgrade - {"alembic_version"}) == set()
    finally:
        engine.dispose()

    command.upgrade(alembic_cfg, "head")

    engine = create_db_engine(f"sqlite:///{temp_db.as_posix()}", enable_wal=False)
    try:
        tables_after_reupgrade = set(inspect(engine).get_table_names())
        assert (tables_after_reupgrade - {"alembic_version"}) == EXPECTED_TABLE_NAMES
    finally:
        engine.dispose()


def test_migration_metadata_matches_models(tmp_path: Path) -> None:
    """Migrated database schema matches Base.metadata with zero autogenerate diffs."""
    temp_db = tmp_path / "alembic_parity.db"
    alembic_cfg = _build_temp_alembic_config(temp_db)

    command.upgrade(alembic_cfg, "head")

    engine = create_db_engine(f"sqlite:///{temp_db.as_posix()}", enable_wal=False)
    try:
        with engine.connect() as conn:
            mc = MigrationContext.configure(
                conn,
                opts={"compare_type": True},
            )
            diffs = compare_metadata(mc, Base.metadata)
            assert diffs == []
    finally:
        engine.dispose()
