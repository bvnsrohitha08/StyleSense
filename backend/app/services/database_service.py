"""Reusable transaction management and database exception translation helpers."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import TypeVar

from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.db.exceptions import (
    DatabaseConflictError,
    DatabaseError,
    DuplicateRecordError,
    InvalidDataError,
)

T = TypeVar("T")


def translate_integrity_error(exc: IntegrityError) -> DatabaseError:
    """Map a SQLAlchemy ``IntegrityError`` to a safe domain database exception.

    Raw SQL statements and internal database details are omitted from the
    returned exception message.
    """
    detail = str(getattr(exc, "orig", exc)).lower()
    if "unique constraint" in detail or "unique" in detail:
        return DuplicateRecordError("A conflicting record already exists.")
    if "check constraint" in detail:
        return InvalidDataError("Provided data violates database validation rules.")
    if "not null constraint" in detail:
        return InvalidDataError("A required field is missing.")
    return DatabaseConflictError("Operation conflicts with existing database relationships.")


@contextmanager
def transaction_scope(db: Session) -> Iterator[Session]:
    """Manage a transactional unit of work around an existing ``Session``.

    Commits on clean exit, translates SQLAlchemy errors into ``DatabaseError``
    subclasses without leaking raw SQL, and rolls back on any failure.
    """
    try:
        yield db
        db.commit()
    except DatabaseError:
        db.rollback()
        raise
    except IntegrityError as exc:
        db.rollback()
        raise translate_integrity_error(exc) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise DatabaseConflictError("Database transaction failed.") from exc
    except Exception:
        db.rollback()
        raise


def run_in_transaction(db: Session, operation: Callable[[Session], T]) -> T:
    """Execute ``operation(db)`` inside ``transaction_scope(db)``."""
    with transaction_scope(db) as session:
        return operation(session)
