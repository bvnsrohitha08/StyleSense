"""FastAPI dependency providers for database sessions and authentication contracts."""

from __future__ import annotations

from collections.abc import Generator

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.modules.auth.models import User

_bearer_scheme = HTTPBearer(auto_error=False)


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


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Authentication dependency contract for verifying the caller identity.

    Fail-closed implementation: until the authentication module provides JWT
    issuance and signature verification, all private API requests fail with
    ``401 Unauthorized``. Never trusts arbitrary user IDs or ``X-User-ID``
    headers. Automated tests override this dependency explicitly via
    ``app.dependency_overrides[get_current_user]``.
    """
    _ = (credentials, db)
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication is required to access this resource.",
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_active_user(
    current_user: User = Depends(get_current_user),
) -> User:
    """Ensure the authenticated user account is active."""
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive.",
        )
    return current_user
