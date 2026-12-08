"""Authentication business logic: password hashing, JWT tokens, and user flows."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
import logging
import secrets
import time
from urllib.parse import quote

import bcrypt
from fastapi import status
import jwt
from jwt import InvalidTokenError
from sqlalchemy.orm import Session

from app.config import is_insecure_jwt_secret, settings
from app.db.exceptions import DuplicateRecordError
from app.modules.auth.auth_validation import (
    ForgotPasswordRequest,
    PasswordResetRequest,
    UserLoginRequest,
    UserProfileUpdateRequest,
    UserRegisterRequest,
)
from app.modules.auth.models import User
from app.modules.auth.repository import (
    clear_password_reset_token,
    consume_password_reset_token,
    create_user,
    email_exists,
    get_user_for_authentication,
    set_password_reset_token,
    update_user_profile,
)
from app.services.database_service import transaction_scope
from app.services.email_service import (
    EmailDeliveryError,
    EmailServiceProtocol,
    get_email_service,
)
from app.utils.api_error import APIError
from app.utils.rate_limit import auth_recovery_rate_limiter

logger = logging.getLogger(__name__)

GENERIC_PASSWORD_RESET_MESSAGE = (
    "If an account exists for this email address, password reset instructions have been initiated."
)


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


def create_access_token(user_id: int, *, token_version: int = 1) -> tuple[str, int]:
    """Create a signed JWT access token for ``user_id`` and return ``(token, expires_in)``."""
    secret = _get_jwt_secret()
    expires_delta = timedelta(minutes=settings.jwt_access_token_expire_minutes)
    now = datetime.now(timezone.utc)
    expire = now + expires_delta
    payload = {
        "sub": str(user_id),
        "type": "access",
        "tv": int(token_version),
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    token = jwt.encode(payload, secret, algorithm=settings.jwt_algorithm)
    return token, int(expires_delta.total_seconds())


def decode_access_token_claims(token: str) -> tuple[int, int | None]:
    """Verify a JWT access token and return ``(user_id, token_version)``."""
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

    if "tv" not in payload:
        return user_id, None

    raw_tv = payload.get("tv")
    if isinstance(raw_tv, bool) or not isinstance(raw_tv, int) or raw_tv < 1:
        raise TokenValidationError("Invalid token version claim.")
    return user_id, int(raw_tv)


def decode_access_token(token: str) -> int:
    """Verify a JWT access token and return the authenticated user ID."""
    user_id, _ = decode_access_token_claims(token)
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


def _hash_reset_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _equalize_recovery_response_floor(started_at: float) -> None:
    """Apply a lightweight bounded response floor compatible with Render Free workers."""
    target_seconds = 0.16 + (secrets.randbelow(90) / 1000.0)
    remaining = target_seconds - (time.monotonic() - started_at)
    if remaining > 0:
        time.sleep(min(remaining, 0.25))


def request_password_reset(
    db: Session,
    payload: ForgotPasswordRequest,
    *,
    client_ip: str = "unknown",
    email_service: EmailServiceProtocol | None = None,
) -> str:
    """Initiate a single-use hashed password reset and dispatch transactional email safely.

    Checks rate limits and global email provider readiness BEFORE querying user
    records so error/timing behavior never discloses account existence.
    """
    ip_key = f"forgot-ip:{(client_ip or 'unknown').strip()}"
    email_digest = hashlib.sha256(payload.email.encode("utf-8")).hexdigest()[:24]
    email_key = f"forgot-email:{email_digest}"

    if not auth_recovery_rate_limiter.allow(ip_key, max_requests=5, window_seconds=900) or not auth_recovery_rate_limiter.allow(email_key, max_requests=5, window_seconds=900):
        raise APIError(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many password reset requests. Please wait a few minutes before trying again.",
            error_code="rate_limit_exceeded",
        )

    mailer = email_service or get_email_service()
    if not mailer.is_configured():
        raise APIError(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Password recovery email delivery is temporarily unavailable.",
            error_code="email_service_unavailable",
        )

    started_at = time.monotonic()
    user = get_user_for_authentication(db, payload.email)
    if user is None or not user.is_active:
        # Equalize local token/digest work and bounded floor before returning generic response.
        _hash_reset_token(secrets.token_urlsafe(32))
        _equalize_recovery_response_floor(started_at)
        return GENERIC_PASSWORD_RESET_MESSAGE

    raw_token = secrets.token_urlsafe(32)
    token_hash = _hash_reset_token(raw_token)
    ttl_minutes = settings.password_reset_token_expire_minutes
    expires_at = (
        datetime.now(timezone.utc) + timedelta(minutes=ttl_minutes)
    ).replace(tzinfo=None)

    with transaction_scope(db):
        set_password_reset_token(
            db,
            user.id,
            token_hash=token_hash,
            expires_at=expires_at,
        )

    base_url = settings.resolved_frontend_base_url.rstrip("/")
    reset_url = f"{base_url}/reset-password?token={quote(raw_token, safe='')}"

    try:
        mailer.send_password_reset_email(
            to_email=user.email,
            reset_url=reset_url,
            expires_in_minutes=ttl_minutes,
            recipient_name=user.name,
        )
    except EmailDeliveryError as exc:
        with transaction_scope(db):
            clear_password_reset_token(
                db,
                user.id,
                expected_token_hash=token_hash,
            )
        logger.warning(
            "Password reset email delivery failed (%s); returning generic response.",
            type(exc).__name__,
        )
        _equalize_recovery_response_floor(started_at)
        return GENERIC_PASSWORD_RESET_MESSAGE

    _equalize_recovery_response_floor(started_at)
    return GENERIC_PASSWORD_RESET_MESSAGE


def reset_user_password(
    db: Session,
    payload: PasswordResetRequest,
    *,
    client_ip: str = "unknown",
) -> str:
    """Validate and atomically consume a single-use reset token, updating password and bumping token_version."""
    ip_key = f"reset-ip:{(client_ip or 'unknown').strip()}"
    if not auth_recovery_rate_limiter.allow(ip_key, max_requests=10, window_seconds=900):
        raise APIError(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many password reset attempts. Please wait a few minutes before trying again.",
            error_code="rate_limit_exceeded",
        )

    token_hash = _hash_reset_token(payload.token)
    new_password_hash = hash_password(payload.password)
    now_utc_naive = datetime.now(timezone.utc).replace(tzinfo=None)

    with transaction_scope(db):
        consumed = consume_password_reset_token(
            db,
            token_hash=token_hash,
            new_password_hash=new_password_hash,
            now_utc_naive=now_utc_naive,
        )

    if not consumed:
        raise APIError(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This password reset link is invalid or has expired. Please request a new reset link.",
            error_code="invalid_or_expired_reset_token",
        )

    return "Your password has been updated. You can now sign in with your new password."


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

    access_token, expires_in = create_access_token(
        user.id,
        token_version=int(getattr(user, "token_version", 1) or 1),
    )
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


def _hash_reset_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _equalize_recovery_response_floor(started_at: float) -> None:
    """Apply a lightweight bounded response floor compatible with Render Free workers."""
    target_seconds = 0.16 + (secrets.randbelow(90) / 1000.0)
    remaining = target_seconds - (time.monotonic() - started_at)
    if remaining > 0:
        time.sleep(min(remaining, 0.25))


def request_password_reset(
    db: Session,
    payload: ForgotPasswordRequest,
    *,
    client_ip: str = "unknown",
    email_service: EmailServiceProtocol | None = None,
) -> str:
    """Initiate a single-use hashed password reset and dispatch transactional email safely.

    Checks rate limits and global email provider readiness BEFORE querying user
    records so error/timing behavior never discloses account existence.
    """
    ip_key = f"forgot-ip:{(client_ip or 'unknown').strip()}"
    email_digest = hashlib.sha256(payload.email.encode("utf-8")).hexdigest()[:24]
    email_key = f"forgot-email:{email_digest}"

    if not auth_recovery_rate_limiter.allow(ip_key, max_requests=5, window_seconds=900) or not auth_recovery_rate_limiter.allow(email_key, max_requests=5, window_seconds=900):
        raise APIError(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many password reset requests. Please wait a few minutes before trying again.",
            error_code="rate_limit_exceeded",
        )

    mailer = email_service or get_email_service()
    if not mailer.is_configured():
        raise APIError(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Password recovery email delivery is temporarily unavailable.",
            error_code="email_service_unavailable",
        )

    started_at = time.monotonic()
    user = get_user_for_authentication(db, payload.email)
    if user is None or not user.is_active:
        # Equalize local token/digest work and bounded floor before returning generic response.
        _hash_reset_token(secrets.token_urlsafe(32))
        _equalize_recovery_response_floor(started_at)
        return GENERIC_PASSWORD_RESET_MESSAGE

    raw_token = secrets.token_urlsafe(32)
    token_hash = _hash_reset_token(raw_token)
    ttl_minutes = settings.password_reset_token_expire_minutes
    expires_at = (
        datetime.now(timezone.utc) + timedelta(minutes=ttl_minutes)
    ).replace(tzinfo=None)

    with transaction_scope(db):
        set_password_reset_token(
            db,
            user.id,
            token_hash=token_hash,
            expires_at=expires_at,
        )

    base_url = settings.resolved_frontend_base_url.rstrip("/")
    reset_url = f"{base_url}/reset-password?token={quote(raw_token, safe='')}"

    try:
        mailer.send_password_reset_email(
            to_email=user.email,
            reset_url=reset_url,
            expires_in_minutes=ttl_minutes,
            recipient_name=user.name,
        )
    except EmailDeliveryError as exc:
        with transaction_scope(db):
            clear_password_reset_token(
                db,
                user.id,
                expected_token_hash=token_hash,
            )
        logger.warning(
            "Password reset email delivery failed (%s); returning generic response.",
            type(exc).__name__,
        )
        _equalize_recovery_response_floor(started_at)
        return GENERIC_PASSWORD_RESET_MESSAGE

    _equalize_recovery_response_floor(started_at)
    return GENERIC_PASSWORD_RESET_MESSAGE


def reset_user_password(
    db: Session,
    payload: PasswordResetRequest,
    *,
    client_ip: str = "unknown",
) -> str:
    """Validate and atomically consume a single-use reset token, updating password and bumping token_version."""
    ip_key = f"reset-ip:{(client_ip or 'unknown').strip()}"
    if not auth_recovery_rate_limiter.allow(ip_key, max_requests=10, window_seconds=900):
        raise APIError(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many password reset attempts. Please wait a few minutes before trying again.",
            error_code="rate_limit_exceeded",
        )

    token_hash = _hash_reset_token(payload.token)
    new_password_hash = hash_password(payload.password)
    now_utc_naive = datetime.now(timezone.utc).replace(tzinfo=None)

    with transaction_scope(db):
        consumed = consume_password_reset_token(
            db,
            token_hash=token_hash,
            new_password_hash=new_password_hash,
            now_utc_naive=now_utc_naive,
        )

    if not consumed:
        raise APIError(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This password reset link is invalid or has expired. Please request a new reset link.",
            error_code="invalid_or_expired_reset_token",
        )

    return "Your password has been updated. You can now sign in with your new password."
