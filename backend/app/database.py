"""SQLAlchemy engine, SQLite connection pragmas, and session factory."""

from __future__ import annotations

from typing import Any

from sqlalchemy import Engine, create_engine, event, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker

from app.config import BACKEND_DIR, resolve_sqlite_database_url, settings


def _is_sqlite_url(database_url: str) -> bool:
    return make_url(database_url).drivername.startswith("sqlite")


def _is_file_sqlite_url(database_url: str) -> bool:
    url = make_url(database_url)
    return url.drivername.startswith("sqlite") and bool(url.database) and url.database != ":memory:"


def create_db_engine(
    database_url: str | None = None,
    *,
    echo: bool | None = None,
    busy_timeout_ms: int | None = None,
    enable_wal: bool = True,
) -> Engine:
    """Create a configured SQLAlchemy engine.

    For SQLite connections, applies ``check_same_thread=False`` and attaches a
    connection listener to enforce foreign keys, set ``busy_timeout``, and
    enable ``WAL`` journal mode on file-based databases.
    """
    raw_url = database_url if database_url is not None else settings.resolved_database_url
    normalized_url, _ = resolve_sqlite_database_url(
        raw_url,
        base_dir=BACKEND_DIR,
        create_parent=True,
    )
    use_echo = settings.database_echo if echo is None else echo
    timeout_ms = settings.sqlite_busy_timeout_ms if busy_timeout_ms is None else busy_timeout_ms

    connect_args: dict[str, Any] = {}
    is_sqlite = _is_sqlite_url(normalized_url)
    is_file_sqlite = _is_file_sqlite_url(normalized_url)

    if is_sqlite:
        connect_args["check_same_thread"] = False

    engine_kwargs: dict[str, Any] = {
        "echo": use_echo,
        "connect_args": connect_args,
        "future": True,
        "pool_pre_ping": True,
    }
    if not is_sqlite:
        engine_kwargs["pool_recycle"] = 1800

    db_engine = create_engine(normalized_url, **engine_kwargs)

    if is_sqlite:
        should_use_wal = enable_wal and is_file_sqlite

        @event.listens_for(db_engine, "connect")
        def _on_sqlite_connect(dbapi_connection: Any, _connection_record: Any) -> None:
            cursor = dbapi_connection.cursor()
            try:
                cursor.execute("PRAGMA foreign_keys = ON")
                cursor.execute(f"PRAGMA busy_timeout = {int(timeout_ms)}")
                if should_use_wal:
                    cursor.execute("PRAGMA journal_mode = WAL")
            finally:
                cursor.close()

    return db_engine


def create_session_factory(target_engine: Engine) -> sessionmaker[Session]:
    """Create a synchronous SQLAlchemy ``sessionmaker`` bound to ``target_engine``."""
    return sessionmaker(
        bind=target_engine,
        class_=Session,
        autocommit=False,
        autoflush=False,
        expire_on_commit=False,
    )


def verify_database_connection(target_engine: Engine | None = None) -> bool:
    """Verify database connectivity by executing ``SELECT 1``."""
    active_engine = target_engine or engine
    with active_engine.connect() as connection:
        result = connection.execute(text("SELECT 1")).scalar_one()
        return result == 1


engine: Engine = create_db_engine()
SessionLocal: sessionmaker[Session] = create_session_factory(engine)
