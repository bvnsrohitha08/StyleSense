"""Repository operations for brands catalog and user clothing preferences."""

from __future__ import annotations

from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.exceptions import (
    DuplicateRecordError,
    InvalidDataError,
    RecordNotFoundError,
    escape_like,
    normalize_pagination,
)
from app.modules.auth.repository import require_user_by_id
from app.modules.preferences.models import Brand, Preference, UserBrand
from app.services.database_service import translate_integrity_error


def validate_budget_and_currency(
    *,
    budget_min: int | None,
    budget_max: int | None,
    currency: str = "INR",
) -> str:
    """Validate minor-unit monetary budget constraints and 3-letter currency code."""
    clean_currency = currency.strip().upper()
    if len(clean_currency) != 3 or not clean_currency.isalpha():
        raise InvalidDataError("Currency must be a valid 3-letter ISO code.")

    if budget_min is not None and budget_min < 0:
        raise InvalidDataError("Minimum budget cannot be negative.")
    if budget_max is not None and budget_max < 0:
        raise InvalidDataError("Maximum budget cannot be negative.")
    if budget_min is not None and budget_max is not None and budget_max < budget_min:
        raise InvalidDataError("Maximum budget must be greater than or equal to minimum budget.")

    return clean_currency


def list_brands(
    db: Session,
    *,
    limit: int = 20,
    offset: int = 0,
) -> list[Brand]:
    """List brands in deterministic alphabetical order."""
    bounded_limit, bounded_offset = normalize_pagination(limit, offset)
    stmt = (
        select(Brand)
        .order_by(Brand.name.asc(), Brand.id.asc())
        .limit(bounded_limit)
        .offset(bounded_offset)
    )
    return list(db.scalars(stmt).all())


def search_brands(
    db: Session,
    query: str,
    *,
    limit: int = 20,
    offset: int = 0,
) -> list[Brand]:
    """Search brands by name using parameterized case-insensitive matching."""
    bounded_limit, bounded_offset = normalize_pagination(limit, offset)
    clean_query = query.strip()
    if not clean_query:
        return list_brands(db, limit=bounded_limit, offset=bounded_offset)

    pattern = f"%{escape_like(clean_query)}%"
    stmt = (
        select(Brand)
        .where(Brand.name.ilike(pattern, escape="\\"))
        .order_by(Brand.name.asc(), Brand.id.asc())
        .limit(bounded_limit)
        .offset(bounded_offset)
    )
    return list(db.scalars(stmt).all())


def list_user_brands(db: Session, user_id: int) -> list[Brand]:
    """Retrieve preferred brands for a user in deterministic alphabetical order."""
    stmt = (
        select(Brand)
        .join(UserBrand, UserBrand.brand_id == Brand.id)
        .where(UserBrand.user_id == user_id)
        .order_by(Brand.name.asc(), Brand.id.asc())
    )
    return list(db.scalars(stmt).all())


def add_user_brand(db: Session, user_id: int, brand_id: int) -> UserBrand:
    """Associate a brand with a user, rejecting missing brands or duplicates."""
    require_user_by_id(db, user_id)
    if db.get(Brand, brand_id) is None:
        raise RecordNotFoundError("Brand not found.")

    existing = db.scalars(
        select(UserBrand).where(UserBrand.user_id == user_id, UserBrand.brand_id == brand_id)
    ).first()
    if existing is not None:
        raise DuplicateRecordError("Brand is already linked to this user.")

    assoc = UserBrand(user_id=user_id, brand_id=brand_id)
    db.add(assoc)
    db.flush()
    return assoc


def remove_user_brand(db: Session, user_id: int, brand_id: int) -> bool:
    """Remove a preferred brand association for a user."""
    result = db.execute(
        delete(UserBrand).where(UserBrand.user_id == user_id, UserBrand.brand_id == brand_id)
    )
    db.flush()
    return bool(result.rowcount)


def replace_user_brands(
    db: Session,
    user_id: int,
    brand_ids: list[int],
) -> list[Brand]:
    """Atomically replace a user's preferred brand selections."""
    require_user_by_id(db, user_id)
    unique_ids = list(dict.fromkeys(brand_ids))

    if unique_ids:
        found_ids = set(db.scalars(select(Brand.id).where(Brand.id.in_(unique_ids))).all())
        if set(unique_ids) - found_ids:
            raise RecordNotFoundError("One or more selected brands do not exist.")

    db.execute(delete(UserBrand).where(UserBrand.user_id == user_id))
    for brand_id in unique_ids:
        db.add(UserBrand(user_id=user_id, brand_id=brand_id))
    db.flush()
    return list_user_brands(db, user_id)


def get_preferences(db: Session, user_id: int) -> Preference | None:
    """Retrieve a user's clothing preference profile."""
    stmt = select(Preference).where(Preference.user_id == user_id)
    return db.scalars(stmt).first()


def upsert_preferences(
    db: Session,
    user_id: int,
    *,
    preferred_fabrics: list[str] | None = None,
    preferred_fit: str | None = None,
    comfort_preferences: dict[str, Any] | None = None,
    budget_min: int | None = None,
    budget_max: int | None = None,
    currency: str = "INR",
) -> Preference:
    """Create or update a user's clothing and budget preferences."""
    require_user_by_id(db, user_id)
    pref = get_preferences(db, user_id)

    effective_min = budget_min if budget_min is not None else (pref.budget_min if pref else None)
    effective_max = budget_max if budget_max is not None else (pref.budget_max if pref else None)
    clean_currency = validate_budget_and_currency(
        budget_min=effective_min,
        budget_max=effective_max,
        currency=currency,
    )

    if pref is None:
        pref = Preference(
            user_id=user_id,
            preferred_fabrics=list(preferred_fabrics) if preferred_fabrics is not None else [],
            preferred_fit=preferred_fit.strip() if preferred_fit and preferred_fit.strip() else None,
            comfort_preferences=dict(comfort_preferences) if comfort_preferences is not None else {},
            budget_min=budget_min,
            budget_max=budget_max,
            currency=clean_currency,
        )
        db.add(pref)
    else:
        if preferred_fabrics is not None:
            pref.preferred_fabrics = list(preferred_fabrics)
        if preferred_fit is not None:
            pref.preferred_fit = preferred_fit.strip() if preferred_fit.strip() else None
        if comfort_preferences is not None:
            pref.comfort_preferences = dict(comfort_preferences)
        if budget_min is not None:
            pref.budget_min = budget_min
        if budget_max is not None:
            pref.budget_max = budget_max
        pref.currency = clean_currency

    try:
        db.flush()
    except IntegrityError as exc:
        raise translate_integrity_error(exc) from exc
    return pref


def update_preferred_fabrics(
    db: Session,
    user_id: int,
    preferred_fabrics: list[str],
) -> Preference:
    """Update a user's preferred fabrics list."""
    cleaned = [f.strip() for f in preferred_fabrics if f and f.strip()]
    return upsert_preferences(db, user_id, preferred_fabrics=cleaned)


def update_preferred_fit(
    db: Session,
    user_id: int,
    preferred_fit: str | None,
) -> Preference:
    """Update a user's preferred garment fit."""
    require_user_by_id(db, user_id)
    pref = get_preferences(db, user_id)
    cleaned = preferred_fit.strip() if preferred_fit and preferred_fit.strip() else None
    if pref is None:
        pref = Preference(
            user_id=user_id,
            preferred_fabrics=[],
            preferred_fit=cleaned,
            comfort_preferences={},
            currency="INR",
        )
        db.add(pref)
    else:
        pref.preferred_fit = cleaned
    db.flush()
    return pref


def update_comfort_preferences(
    db: Session,
    user_id: int,
    comfort_preferences: dict[str, Any],
) -> Preference:
    """Update a user's structured comfort preferences JSON."""
    return upsert_preferences(db, user_id, comfort_preferences=comfort_preferences)


def update_budget_range(
    db: Session,
    user_id: int,
    *,
    budget_min: int | None,
    budget_max: int | None,
    currency: str | None = None,
) -> Preference:
    """Update a user's budget range (in integer minor units) and optional currency."""
    require_user_by_id(db, user_id)
    pref = get_preferences(db, user_id)
    effective_currency = currency or (pref.currency if pref else "INR")
    clean_currency = validate_budget_and_currency(
        budget_min=budget_min,
        budget_max=budget_max,
        currency=effective_currency,
    )

    if pref is None:
        pref = Preference(
            user_id=user_id,
            preferred_fabrics=[],
            comfort_preferences={},
            budget_min=budget_min,
            budget_max=budget_max,
            currency=clean_currency,
        )
        db.add(pref)
    else:
        pref.budget_min = budget_min
        pref.budget_max = budget_max
        pref.currency = clean_currency

    try:
        db.flush()
    except IntegrityError as exc:
        raise translate_integrity_error(exc) from exc
    return pref
