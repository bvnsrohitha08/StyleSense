"""Repository operations for user authentication and profile records."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.exceptions import DuplicateRecordError, InvalidDataError, RecordNotFoundError
from app.modules.auth.models import User
from app.services.database_service import translate_integrity_error


def normalize_email(email: str) -> str:
    """Normalize an email address to lowercase stripped form."""
    normalized = email.strip().lower()
    if not normalized or "@" not in normalized:
        raise InvalidDataError("A valid email address is required.")
    return normalized


def create_user(
    db: Session,
    *,
    name: str,
    email: str,
    password_hash: str,
    is_active: bool = True,
) -> User:
    """Create a user with a pre-computed password hash.

    Never accepts or stores plaintext passwords. Does not commit.
    """
    clean_name = name.strip()
    if not clean_name:
        raise InvalidDataError("User name cannot be empty.")
    if not password_hash or not password_hash.strip():
        raise InvalidDataError("A pre-hashed password is required.")

    normalized_email = normalize_email(email)
    if email_exists(db, normalized_email):
        raise DuplicateRecordError("An account with this email already exists.")

    user = User(
        name=clean_name,
        email=normalized_email,
        password_hash=password_hash,
        is_active=is_active,
    )
    db.add(user)
    try:
        db.flush()
    except IntegrityError as exc:
        raise translate_integrity_error(exc) from exc
    return user


def get_user_by_id(
    db: Session,
    user_id: int,
    *,
    active_only: bool = False,
) -> User | None:
    """Retrieve a user by primary key, optionally filtering to active users."""
    stmt = select(User).where(User.id == user_id)
    if active_only:
        stmt = stmt.where(User.is_active.is_(True))
    return db.scalars(stmt).first()


def require_user_by_id(
    db: Session,
    user_id: int,
    *,
    active_only: bool = False,
) -> User:
    """Retrieve a user by ID or raise ``RecordNotFoundError``."""
    user = get_user_by_id(db, user_id, active_only=active_only)
    if user is None:
        raise RecordNotFoundError("User not found.")
    return user


def get_user_for_authentication(db: Session, email: str) -> User | None:
    """Internal authentication lookup returning the user (including password_hash).

    Must only be used by authentication verification flows, never directly
    serialized to public API responses.
    """
    normalized_email = normalize_email(email)
    stmt = select(User).where(User.email == normalized_email)
    return db.scalars(stmt).first()


def email_exists(db: Session, email: str) -> bool:
    """Check whether a normalized email address is already registered."""
    normalized_email = normalize_email(email)
    stmt = select(User.id).where(User.email == normalized_email)
    return db.scalars(stmt).first() is not None


def update_user_profile(
    db: Session,
    user_id: int,
    *,
    name: str | None = None,
    email: str | None = None,
) -> User:
    """Update allowed profile fields (name and/or normalized email) for a user."""
    user = require_user_by_id(db, user_id)

    if name is not None:
        clean_name = name.strip()
        if not clean_name:
            raise InvalidDataError("User name cannot be empty.")
        user.name = clean_name

    if email is not None:
        normalized_email = normalize_email(email)
        existing_id = db.scalars(
            select(User.id).where(User.email == normalized_email, User.id != user_id)
        ).first()
        if existing_id is not None:
            raise DuplicateRecordError("An account with this email already exists.")
        user.email = normalized_email

    try:
        db.flush()
    except IntegrityError as exc:
        raise translate_integrity_error(exc) from exc
    return user


def update_password_hash(db: Session, user_id: int, new_password_hash: str) -> User:
    """Replace an existing user's stored password hash."""
    if not new_password_hash or not new_password_hash.strip():
        raise InvalidDataError("A valid password hash is required.")
    user = require_user_by_id(db, user_id)
    user.password_hash = new_password_hash
    db.flush()
    return user


def set_password_reset_token(
    db: Session,
    user_id: int,
    *,
    token_hash: str,
    expires_at: datetime,
) -> User:
    """Store a hashed single-use reset token, replacing any previous unused token."""
    user = require_user_by_id(db, user_id)
    user.password_reset_token_hash = token_hash
    user.password_reset_expires_at = expires_at
    db.flush()
    return user


def clear_password_reset_token(
    db: Session,
    user_id: int,
    *,
    expected_token_hash: str,
) -> bool:
    """Conditionally clear an unused password reset token matching ``expected_token_hash``.

    Matching ``expected_token_hash`` ensures a slower failed email delivery never
    erases a newer valid reset token written by a concurrent request.
    """
    result = db.execute(
        update(User)
        .where(
            User.id == user_id,
            User.password_reset_token_hash == expected_token_hash,
        )
        .values(password_reset_token_hash=None, password_reset_expires_at=None)
    )
    db.flush()
    return int(result.rowcount or 0) == 1


def consume_password_reset_token(
    db: Session,
    *,
    token_hash: str,
    new_password_hash: str,
    now_utc_naive: datetime,
) -> bool:
    """Atomically consume a valid hashed reset token, update password, and bump token_version."""
    stmt = (
        update(User)
        .where(
            User.password_reset_token_hash == token_hash,
            User.password_reset_expires_at.is_not(None),
            User.password_reset_expires_at > now_utc_naive,
            User.is_active.is_(True),
        )
        .values(
            password_hash=new_password_hash,
            password_reset_token_hash=None,
            password_reset_expires_at=None,
            token_version=User.token_version + 1,
            updated_at=now_utc_naive,
        )
    )
    result = db.execute(stmt)
    db.flush()
    return int(result.rowcount or 0) == 1


def set_user_active_status(db: Session, user_id: int, is_active: bool) -> User:
    """Activate or deactivate a user account."""
    user = require_user_by_id(db, user_id)
    user.is_active = bool(is_active)
    db.flush()
    return user


def to_safe_user_dict(user: User) -> dict[str, Any]:
    """Serialize safe public user fields, explicitly omitting ``password_hash``."""
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "is_active": user.is_active,
        "created_at": user.created_at.isoformat() if user.created_at else None,
        "updated_at": user.updated_at.isoformat() if user.updated_at else None,
    }
