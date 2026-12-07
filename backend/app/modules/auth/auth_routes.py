"""FastAPI routes for authentication and user profile management."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.dependencies import get_current_active_user, get_db
from app.modules.auth.auth_controller import (
    get_me_controller,
    login_controller,
    logout_controller,
    register_controller,
    update_me_controller,
)
from app.modules.auth.auth_validation import (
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
