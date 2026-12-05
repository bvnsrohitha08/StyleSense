"""FastAPI dependency providers for database sessions."""

from __future__ import annotations

from collections.abc import Generator

from sqlalchemy.orm import Session

from app.database import SessionLocal


def get_db() -> Generator[Session, None, None]:
    """Yield a scoped SQLAlchemy session per request and always close it.

    Rolls back the active transaction if an unhandled exception occurs.
    Routes and services are responsible for explicit commits when persisting
    changes.
    """
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
