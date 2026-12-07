"""Consistent database exceptions and shared query helpers."""

from __future__ import annotations

DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100


class DatabaseError(Exception):
    """Base exception for all StyleSense database access layer errors."""


class RecordNotFoundError(DatabaseError):
    """Raised when a requested record is missing or inaccessible to the caller."""


class DuplicateRecordError(DatabaseError):
    """Raised when an operation violates a uniqueness or duplicate-link rule."""


class InvalidDataError(DatabaseError):
    """Raised when input values fail domain or schema validation."""


class OwnershipViolationError(DatabaseError):
    """Raised when a cross-user or unauthorized namespace operation is attempted."""


class DatabaseConflictError(DatabaseError):
    """Raised when a database constraint or state conflict blocks the operation."""


def normalize_pagination(limit: int = DEFAULT_PAGE_SIZE, offset: int = 0) -> tuple[int, int]:
    """Validate and bound pagination parameters.

    Args:
        limit: Requested page size (defaults to 20, clamped to 100).
        offset: Zero-based row offset.

    Returns:
        A ``(bounded_limit, offset)`` tuple.

    Raises:
        InvalidDataError: If ``limit < 1`` or ``offset < 0``.
    """
    if limit < 1:
        raise InvalidDataError("Pagination limit must be at least 1.")
    if offset < 0:
        raise InvalidDataError("Pagination offset cannot be negative.")
    return min(limit, MAX_PAGE_SIZE), offset


def escape_like(term: str) -> str:
    """Escape SQL LIKE wildcard characters for safe parameterized pattern matching."""
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
