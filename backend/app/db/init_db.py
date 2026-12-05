"""Safe SQLite database file and connection initialization.

Note:
    This module intentionally does NOT call ``Base.metadata.create_all()``.
    Alembic migrations (Phase 2) will serve as the single authoritative
    mechanism for creating and evolving database tables.
"""

from __future__ import annotations

from pathlib import Path

from sqlalchemy import Engine

from app.config import settings
from app.database import engine, verify_database_connection


def init_db(target_engine: Engine | None = None) -> Path | None:
    """Initialize the database file and verify connectivity safely.

    Ensures the parent directory exists, opens a connection so SQLite creates
    the database file and applies connection pragmas (foreign keys, busy
    timeout, WAL mode), and verifies ``SELECT 1`` succeeds.
    """
    active_engine = target_engine or engine
    db_path = settings.database_path
    if db_path is not None:
        db_path.parent.mkdir(parents=True, exist_ok=True)

    if not verify_database_connection(active_engine):
        raise RuntimeError("Database connectivity verification failed during initialization.")

    return db_path


if __name__ == "__main__":
    resolved = init_db()
    print(f"Database initialized and verified at: {resolved}")
