"""FastAPI routes for user clothing, style, and brand preferences."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Path, status
from sqlalchemy.orm import Session

from app.dependencies import get_current_active_user, get_db
from app.modules.auth.models import User
from app.modules.preferences.preference_controller import (
    add_user_brand_controller,
    list_user_brands_controller,
    patch_preferences_controller,
    remove_user_brand_controller,
    replace_user_brands_controller,
    upsert_preferences_controller,
)
from app.modules.preferences.preference_validation import (
    PreferencePatchRequest,
    UserBrandsUpdateRequest,
)
from app.schemas.common import (
    BrandResponse,
    MessageResponse,
    PreferenceResponse,
    PreferenceUpdate,
)

router = APIRouter(prefix="/preferences", tags=["Preferences"])


@router.put(
    "",
    response_model=PreferenceResponse,
    status_code=status.HTTP_200_OK,
)
def upsert_my_preferences(
    payload: PreferenceUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> PreferenceResponse:
    """Create or replace the authenticated user's style and budget preferences."""
    return upsert_preferences_controller(db, current_user.id, payload)


@router.patch(
    "",
    response_model=PreferenceResponse,
    status_code=status.HTTP_200_OK,
)
def patch_my_preferences(
    payload: PreferencePatchRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> PreferenceResponse:
    """Partially update the authenticated user's style and budget preferences."""
    return patch_preferences_controller(db, current_user.id, payload)


@router.get(
    "/brands",
    response_model=list[BrandResponse],
    status_code=status.HTTP_200_OK,
)
def list_my_preferred_brands(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> list[BrandResponse]:
    """Retrieve preferred brands selected by the authenticated user."""
    return list_user_brands_controller(db, current_user.id)


@router.put(
    "/brands",
    response_model=list[BrandResponse],
    status_code=status.HTTP_200_OK,
)
def replace_my_preferred_brands(
    payload: UserBrandsUpdateRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> list[BrandResponse]:
    """Atomically replace the authenticated user's preferred brand selections."""
    return replace_user_brands_controller(db, current_user.id, payload)


@router.post(
    "/brands/{brand_id}",
    response_model=MessageResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_my_preferred_brand(
    brand_id: int = Path(..., ge=1),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Add a brand to the authenticated user's preferred brands."""
    return add_user_brand_controller(db, current_user.id, brand_id)


@router.delete(
    "/brands/{brand_id}",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
)
def remove_my_preferred_brand(
    brand_id: int = Path(..., ge=1),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Remove a brand from the authenticated user's preferred brands."""
    return remove_user_preferred_brand_controller(db, current_user.id, brand_id)
