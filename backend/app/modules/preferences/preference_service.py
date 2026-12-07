"""Business logic for user clothing, style, and brand preferences."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.db.exceptions import RecordNotFoundError
from app.modules.preferences.models import Brand, Preference
from app.modules.preferences.preference_validation import PreferencePatchRequest
from app.modules.preferences.repository import (
    add_user_brand,
    get_preferences,
    list_user_brands,
    remove_user_brand,
    replace_user_brands,
    update_budget_range,
    update_preferred_fit,
    upsert_preferences,
)
from app.schemas.common import PreferenceUpdate
from app.services.database_service import transaction_scope


def _clean_fabrics(fabrics: list[str] | None) -> list[str] | None:
    if fabrics is None:
        return None
    return [item.strip() for item in fabrics if item and item.strip()]


def upsert_user_preferences(
    db: Session,
    user_id: int,
    payload: PreferenceUpdate,
) -> Preference:
    """Create or update the authenticated user's preferences."""
    fabrics = _clean_fabrics(payload.preferred_fabrics)
    with transaction_scope(db):
        pref = update_budget_range(
            db,
            user_id,
            budget_min=payload.budget_min,
            budget_max=payload.budget_max,
            currency=payload.currency,
        )
        pref = upsert_preferences(
            db,
            user_id,
            preferred_fabrics=fabrics if fabrics is not None else [],
            preferred_fit=payload.preferred_fit,
            comfort_preferences=payload.comfort_preferences if payload.comfort_preferences is not None else {},
            budget_min=payload.budget_min,
            budget_max=payload.budget_max,
            currency=payload.currency,
        )
        if payload.preferred_fit is None:
            pref = update_preferred_fit(db, user_id, None)
    db.refresh(pref)
    return pref


def patch_user_preferences(
    db: Session,
    user_id: int,
    payload: PreferencePatchRequest,
) -> Preference:
    """Partially update (or initialize) the authenticated user's preferences."""
    fields = payload.model_fields_set
    existing = get_preferences(db, user_id)
    effective_currency = (
        payload.currency
        if "currency" in fields and payload.currency is not None
        else (existing.currency if existing is not None else "INR")
    )
    fabrics = _clean_fabrics(payload.preferred_fabrics) if "preferred_fabrics" in fields else None

    with transaction_scope(db):
        pref = upsert_preferences(
            db,
            user_id,
            preferred_fabrics=fabrics,
            preferred_fit=payload.preferred_fit if "preferred_fit" in fields else None,
            comfort_preferences=(
                payload.comfort_preferences if "comfort_preferences" in fields else None
            ),
            budget_min=payload.budget_min if "budget_min" in fields else None,
            budget_max=payload.budget_max if "budget_max" in fields else None,
            currency=effective_currency,
        )
        if "preferred_fit" in fields and payload.preferred_fit is None:
            pref = update_preferred_fit(db, user_id, None)
        if "budget_min" in fields or "budget_max" in fields:
            next_min = payload.budget_min if "budget_min" in fields else pref.budget_min
            next_max = payload.budget_max if "budget_max" in fields else pref.budget_max
            pref = update_budget_range(
                db,
                user_id,
                budget_min=next_min,
                budget_max=next_max,
                currency=effective_currency,
            )
    db.refresh(pref)
    return pref


def get_user_preferred_brands(db: Session, user_id: int) -> list[Brand]:
    """Retrieve preferred brands selected by the authenticated user."""
    return list_user_brands(db, user_id)


def replace_user_preferred_brands(
    db: Session,
    user_id: int,
    brand_ids: list[int],
) -> list[Brand]:
    """Atomically replace the authenticated user's preferred brand selections."""
    with transaction_scope(db):
        brands = replace_user_brands(db, user_id, brand_ids)
    return brands


def add_user_preferred_brand(db: Session, user_id: int, brand_id: int) -> None:
    """Link a brand to the authenticated user's preferred brands."""
    with transaction_scope(db):
        add_user_brand(db, user_id, brand_id)


def remove_user_preferred_brand(db: Session, user_id: int, brand_id: int) -> None:
    """Remove a brand from the authenticated user's preferred brands."""
    with transaction_scope(db):
        removed = remove_user_brand(db, user_id, brand_id)
    if not removed:
        raise RecordNotFoundError("Brand preference not found.")
