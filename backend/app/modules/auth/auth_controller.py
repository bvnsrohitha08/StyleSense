"""Controller handlers for authentication and current-user profile endpoints."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.modules.auth.auth_service import (
    authenticate_user,
    register_user,
    request_password_reset,
    reset_user_password,
    update_authenticated_user_profile,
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


def register_controller(db: Session, payload: UserRegisterRequest) -> UserProfileResponse:
    """Handle user registration and return safe user profile data."""
    user = register_user(db, payload)
    return UserProfileResponse.model_validate(user)


def login_controller(db: Session, payload: UserLoginRequest) -> TokenResponse:
    """Handle user login and return an access token response."""
    _, access_token, expires_in = authenticate_user(db, payload)
    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=expires_in,
    )


def get_me_controller(current_user: User) -> UserProfileResponse:
    """Return the authenticated user's safe profile."""
    return UserProfileResponse.model_validate(current_user)


def update_me_controller(
    db: Session,
    current_user: User,
    payload: UserProfileUpdateRequest,
) -> UserProfileResponse:
    """Update the authenticated user's profile and return safe user data."""
    updated_user = update_authenticated_user_profile(db, current_user.id, payload)
    return UserProfileResponse.model_validate(updated_user)


def logout_controller() -> MessageResponse:
    """Stateless JWT logout confirmation (client discards token)."""
    return MessageResponse(
        message="Logged out successfully. Discard the access token on the client."
    )


def forgot_password_controller(
    db: Session,
    payload: ForgotPasswordRequest,
    *,
    client_ip: str = "unknown",
) -> MessageResponse:
    """Process forgot-password request and return a generic non-enumerating confirmation."""
    msg = request_password_reset(db, payload, client_ip=client_ip)
    return MessageResponse(message=msg)


def reset_password_controller(
    db: Session,
    payload: PasswordResetRequest,
    *,
    client_ip: str = "unknown",
) -> MessageResponse:
    """Process password reset with single-use hashed token and session invalidation."""
    msg = reset_user_password(db, payload, client_ip=client_ip)
    return MessageResponse(message=msg)
