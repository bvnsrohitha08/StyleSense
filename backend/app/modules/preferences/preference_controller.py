"""Controller handlers for user clothing, style, and brand preference endpoints."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.modules.preferences.preference_service import (
    add_user_preferred_brand,
    get_user_preferred_brands,
    patch_user_preferences,
    remove_user_preferred_brand,
    replace_user_preferred_brands,
    upsert_user_preferences,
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


def upsert_preferences_controller(
    db: Session,
    user_id: int,
    payload: PreferenceUpdate,
) -> PreferenceResponse:
    pref = upsert_user_preferences(db, user_id, payload)
    return PreferenceResponse.model_validate(pref)


def patch_preferences_controller(
    db: Session,
    user_id: int,
    payload: PreferencePatchRequest,
) -> PreferenceResponse:
    pref = patch_user_preferences(db, user_id, payload)
    return PreferenceResponse.model_validate(pref)


def list_user_brands_controller(db: Session, user_id: int) -> list[BrandResponse]:
    brands = get_user_preferred_brands(db, user_id)
    return [BrandResponse.model_validate(item) for item in brands]


def replace_user_brands_controller(
    db: Session,
    user_id: int,
    payload: UserBrandsUpdateRequest,
) -> list[BrandResponse]:
    brands = replace_user_preferred_brands(db, user_id, payload.brand_ids)
    return [BrandResponse.model_validate(item) for item in brands]


def add_user_brand_controller(
    db: Session,
    user_id: int,
    brand_id: int,
) -> MessageResponse:
    add_user_preferred_brand(db, user_id, brand_id)
    return MessageResponse(message="Brand added to preferences.")


def remove_user_brand_controller(
    db: Session,
    user_id: int,
    brand_id: int,
) -> MessageResponse:
    remove_user_preferred_brand(db, user_id, brand_id)
    return MessageResponse(message="Brand removed from preferences.")
