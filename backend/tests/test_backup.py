"""Tests for safe SQLite WAL backup and temporary-database restoration."""

from __future__ import annotations

from pathlib import Path

from alembic import command
from alembic.config import Config
import pytest

from app.config import BACKEND_DIR
from app.database import create_db_engine, create_session_factory
from scripts.backup_database import (
    create_database_backup,
    restore_database_backup,
    verify_sqlite_file_integrity,
)
from scripts.seed_database import run_seed


def test_sqlite_backup_and_temp_restoration(tmp_path: Path) -> None:
    """Backup uses SQLite backup API, avoids overwrites, and restores cleanly to temp DB."""
    source_db = tmp_path / "source_wal.db"
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", f"sqlite:///{source_db.as_posix()}")
    command.upgrade(cfg, "head")

    engine = create_db_engine(f"sqlite:///{source_db.as_posix()}", enable_wal=True)
    sf = create_session_factory(engine)
    try:
        code, _ = run_seed(
            demo=True,
            session_factory=sf,
            app_env="development",
            is_local_sqlite=True,
        )
        assert code == 0
    finally:
        engine.dispose()

    backup_dir = tmp_path / "backups"
    backup_1, tables_1 = create_database_backup(source_path=source_db, output_dir=backup_dir)
    backup_2, tables_2 = create_database_backup(source_path=source_db, output_dir=backup_dir)

    assert backup_1.exists()
    assert backup_2.exists()
    assert backup_1 != backup_2
    assert tables_1 == tables_2 == 20  # 19 app tables + alembic_version

    ok, verified_tables = verify_sqlite_file_integrity(backup_1)
    assert ok is True
    assert verified_tables == 20

    restored_db = tmp_path / "restored" / "restored.db"
    restored_tables = restore_database_backup(backup_1, restored_db)
    assert restored_db.exists()
    assert restored_tables == 20

    with pytest.raises(FileExistsError):
        restore_database_backup(backup_1, restored_db)
