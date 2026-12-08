"""FastAPI routes for authentication and user profile management."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.config import settings
from app.dependencies import get_current_active_user, get_db
from app.modules.auth.auth_controller import (
    forgot_password_controller,
    get_me_controller,
    login_controller,
    logout_controller,
    register_controller,
    reset_password_controller,
    update_me_controller,
)
from app.modules.auth.auth_validation import (
    ForgotPasswordRequest,
    PasswordResetRequest,
    TokenResponse,
    UserLoginRequest,
    UserProfileUpdateRequest,
    UserRegisterRequest,
)
from app.modules.auth.models import User
from app.schemas.common import MessageResponse, UserProfileResponse

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserProfileResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(
    payload: UserRegisterRequest,
    db: Session = Depends(get_db),
) -> UserProfileResponse:
    """Register a new StyleSense user account."""
    return register_controller(db, payload)


@router.post(
    "/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
)
def login(
    payload: UserLoginRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Authenticate with email and password and issue a JWT access token."""
    return login_controller(db, payload)


@router.get(
    "/me",
    response_model=UserProfileResponse,
    status_code=status.HTTP_200_OK,
)
def get_me(
    current_user: User = Depends(get_current_active_user),
) -> UserProfileResponse:
    """Return the currently authenticated user's profile."""
    return get_me_controller(current_user)


@router.put(
    "/me",
    response_model=UserProfileResponse,
    status_code=status.HTTP_200_OK,
)
def update_me(
    payload: UserProfileUpdateRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> UserProfileResponse:
    """Update the currently authenticated user's name and/or email."""
    return update_me_controller(db, current_user, payload)


@router.post(
    "/logout",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
)
def logout(
    _current_user: User = Depends(get_current_active_user),
) -> MessageResponse:
    """Stateless JWT logout endpoint."""
    return logout_controller()


def _extract_client_ip(request: Request) -> str:
    """Extract client IP safely across direct connections and reverse-proxy deployments.

    Forwarded headers are only consulted in production (``settings.is_production``),
    where Render sits in front of the service; in non-production / direct connections,
    ``X-Forwarded-For`` is ignored so callers cannot forge rate-limit buckets.
    In production, the rightmost ``X-Forwarded-For`` entry appended by the proxy is
    preferred over spoofable leftmost client entries, falling back to ``request.client.host``.
    """
    if settings.is_production:
        forwarded = request.headers.get("x-forwarded-for", "").strip()
        if forwarded:
            hops = [part.strip() for part in forwarded.split(",") if part.strip()]
            if hops:
                return hops[-1][:64]
    return request.client.host if request.client is not None else "unknown"


@router.post(
    "/forgot-password",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
)
def forgot_password(
    payload: ForgotPasswordRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Send a password recovery link without disclosing whether an account exists."""
    return forgot_password_controller(
        db,
        payload,
        client_ip=_extract_client_ip(request),
    )


@router.post(
    "/reset-password",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
)
def reset_password(
    payload: PasswordResetRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Verify a single-use reset token, update the password, and invalidate prior sessions."""
    return reset_password_controller(
        db,
        payload,
        client_ip=_extract_client_ip(request),
    )
