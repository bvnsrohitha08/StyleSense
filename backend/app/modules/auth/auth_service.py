"""Authentication business logic: password hashing, JWT tokens, and user flows."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import bcrypt
from fastapi import status
import jwt
from jwt import InvalidTokenError
from sqlalchemy.orm import Session

from app.config import is_insecure_jwt_secret, settings
from app.db.exceptions import DuplicateRecordError
from app.modules.auth.auth_validation import (
    UserLoginRequest,
    UserProfileUpdateRequest,
    UserRegisterRequest,
)
from app.modules.auth.models import User
from app.modules.auth.repository import (
    create_user,
    email_exists,
    get_user_for_authentication,
    update_user_profile,
)
from app.services.database_service import transaction_scope
from app.utils.api_error import APIError


class TokenValidationError(Exception):
    """Raised when a JWT access token is missing, malformed, or expired."""


def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())
    return hashed.decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash."""
    if not plain_password or not password_hash:
        return False
    password_bytes = plain_password.encode("utf-8")
    if len(password_bytes) > 72:
        return False
    try:
        return bcrypt.checkpw(password_bytes, password_hash.encode("utf-8"))
    except ValueError:
        return False


def _get_jwt_secret() -> str:
    secret = (settings.jwt_secret_key or "").strip()
    if is_insecure_jwt_secret(secret, production=settings.is_production):
        raise APIError(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authentication secret key is not properly configured.",
            error_code="auth_configuration_error",
        )
    return secret


def create_access_token(user_id: int) -> tuple[str, int]:
    """Create a signed JWT access token for ``user_id`` and return ``(token, expires_in)``."""
    secret = _get_jwt_secret()
    expires_delta = timedelta(minutes=settings.jwt_access_token_expire_minutes)
    now = datetime.now(timezone.utc)
    expire = now + expires_delta
    payload = {
        "sub": str(user_id),
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    token = jwt.encode(payload, secret, algorithm=settings.jwt_algorithm)
    return token, int(expires_delta.total_seconds())


def decode_access_token(token: str) -> int:
    """Verify a JWT access token and return the authenticated user ID."""
    secret = (settings.jwt_secret_key or "").strip()
    if is_insecure_jwt_secret(secret, production=settings.is_production):
        raise TokenValidationError("Authentication secret key is not properly configured.")

    try:
        payload = jwt.decode(
            token,
            secret,
            algorithms=[settings.jwt_algorithm],
            options={"require": ["sub", "exp"]},
        )
    except InvalidTokenError as exc:
        raise TokenValidationError("Invalid or expired authentication token.") from exc

    if payload.get("type") != "access":
        raise TokenValidationError("Invalid token type.")

    subject = payload.get("sub")
    if not isinstance(subject, str) or not subject.isdigit():
        raise TokenValidationError("Invalid token subject.")

    user_id = int(subject)
    if user_id <= 0:
        raise TokenValidationError("Invalid token subject.")
    return user_id


def register_user(db: Session, payload: UserRegisterRequest) -> User:
    """Register a new active user with a securely hashed password."""
    if email_exists(db, payload.email):
        raise DuplicateRecordError("An account with this email already exists.")

    password_hash = hash_password(payload.password)
    with transaction_scope(db):
        user = create_user(
            db,
            name=payload.name,
            email=payload.email,
            password_hash=password_hash,
            is_active=True,
        )
    db.refresh(user)
    return user


def authenticate_user(db: Session, payload: UserLoginRequest) -> tuple[User, str, int]:
    """Verify credentials and issue a signed JWT access token for an active user."""
    user = get_user_for_authentication(db, payload.email)
    if user is None or not verify_password(payload.password, user.password_hash):
        raise APIError(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            error_code="invalid_credentials",
        )

    if not user.is_active:
        raise APIError(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive.",
            error_code="inactive_user",
        )

    access_token, expires_in = create_access_token(user.id)
    return user, access_token, expires_in


def update_authenticated_user_profile(
    db: Session,
    user_id: int,
    payload: UserProfileUpdateRequest,
) -> User:
    """Update the authenticated user's name and/or normalized email."""
    with transaction_scope(db):
        user = update_user_profile(
            db,
            user_id,
            name=payload.name,
            email=payload.email,
        )
    db.refresh(user)
    return user
