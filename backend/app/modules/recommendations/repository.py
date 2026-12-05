"""Repository operations for AI outfit recommendations, outfit items, and feedback."""

from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.db.exceptions import (
    DuplicateRecordError,
    InvalidDataError,
    OwnershipViolationError,
    RecordNotFoundError,
    normalize_pagination,
)
from app.modules.auth.repository import require_user_by_id
from app.modules.closet.models import ClothingItem
from app.modules.recommendations.models import Outfit, OutfitFeedback, OutfitItem
from app.services.database_service import translate_integrity_error


def _validate_owned_active_items(
    db: Session,
    user_id: int,
    clothing_item_ids: list[int],
) -> list[int]:
    """Validate uniqueness, ownership, and active status of clothing item IDs."""
    if len(set(clothing_item_ids)) != len(clothing_item_ids):
        raise DuplicateRecordError("Duplicate clothing items are not allowed in an outfit.")
    if not clothing_item_ids:
        return []

    items = list(
        db.scalars(
            select(ClothingItem).where(
                ClothingItem.id.in_(clothing_item_ids),
                ClothingItem.user_id == user_id,
            )
        ).all()
    )
    items_by_id = {item.id: item for item in items}

    if len(items_by_id) != len(clothing_item_ids):
        raise OwnershipViolationError(
            "One or more clothing items do not exist or are not accessible."
        )

    for item_id in clothing_item_ids:
        if not items_by_id[item_id].is_active:
            raise InvalidDataError("Inactive clothing items cannot be added to an outfit.")

    return list(clothing_item_ids)


def create_outfit(
    db: Session,
    user_id: int,
    *,
    name: str,
    occasion: str | None = None,
    ai_reasoning: str | None = None,
    is_saved: bool = False,
    clothing_item_ids: list[int] | None = None,
) -> Outfit:
    """Atomically create an outfit and associate validated owned clothing items."""
    require_user_by_id(db, user_id)
    clean_name = name.strip()
    if not clean_name:
        raise InvalidDataError("Outfit name cannot be empty.")

    validated_ids = _validate_owned_active_items(db, user_id, clothing_item_ids or [])

    try:
        with db.begin_nested():
            outfit = Outfit(
                user_id=user_id,
                name=clean_name,
                occasion=occasion.strip() if occasion and occasion.strip() else None,
                ai_reasoning=ai_reasoning,
                is_saved=bool(is_saved),
            )
            db.add(outfit)
            db.flush()

            for item_id in validated_ids:
                db.add(
                    OutfitItem(
                        outfit_id=outfit.id,
                        clothing_item_id=item_id,
                        user_id=user_id,
                    )
                )
            db.flush()
    except IntegrityError as exc:
        raise translate_integrity_error(exc) from exc

    return require_outfit(db, user_id, outfit.id)


def get_outfit(db: Session, user_id: int, outfit_id: int) -> Outfit | None:
    """Retrieve an owned outfit with eagerly loaded items and feedback."""
    stmt = (
        select(Outfit)
        .options(
            selectinload(Outfit.outfit_items).selectinload(OutfitItem.clothing_item),
            selectinload(Outfit.feedbacks),
        )
        .where(Outfit.id == outfit_id, Outfit.user_id == user_id)
    )
    return db.scalars(stmt).first()


def require_outfit(db: Session, user_id: int, outfit_id: int) -> Outfit:
    """Retrieve an owned outfit or raise ``RecordNotFoundError``."""
    outfit = get_outfit(db, user_id, outfit_id)
    if outfit is None:
        raise RecordNotFoundError("Outfit not found.")
    return outfit


def list_outfits(
    db: Session,
    user_id: int,
    *,
    saved_only: bool = False,
    occasion: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> list[Outfit]:
    """List outfits owned by ``user_id`` with optional saved/occasion filters."""
    bounded_limit, bounded_offset = normalize_pagination(limit, offset)
    stmt = (
        select(Outfit)
        .options(
            selectinload(Outfit.outfit_items).selectinload(OutfitItem.clothing_item),
            selectinload(Outfit.feedbacks),
        )
        .where(Outfit.user_id == user_id)
    )
    if saved_only:
        stmt = stmt.where(Outfit.is_saved.is_(True))
    if occasion is not None and occasion.strip():
        stmt = stmt.where(Outfit.occasion.ilike(occasion.strip()))

    stmt = (
        stmt.order_by(Outfit.created_at.desc(), Outfit.id.desc())
        .limit(bounded_limit)
        .offset(bounded_offset)
    )
    return list(db.scalars(stmt).all())


def add_clothing_item_to_outfit(
    db: Session,
    user_id: int,
    outfit_id: int,
    clothing_item_id: int,
) -> OutfitItem:
    """Associate an owned active clothing item with an owned outfit."""
    require_outfit(db, user_id, outfit_id)
    _validate_owned_active_items(db, user_id, [clothing_item_id])

    existing = db.scalars(
        select(OutfitItem).where(
            OutfitItem.outfit_id == outfit_id,
            OutfitItem.clothing_item_id == clothing_item_id,
        )
    ).first()
    if existing is not None:
        raise DuplicateRecordError("Clothing item is already in this outfit.")

    assoc = OutfitItem(
        outfit_id=outfit_id,
        clothing_item_id=clothing_item_id,
        user_id=user_id,
    )
    db.add(assoc)
    try:
        db.flush()
    except IntegrityError as exc:
        raise translate_integrity_error(exc) from exc
    return assoc


def remove_clothing_item_from_outfit(
    db: Session,
    user_id: int,
    outfit_id: int,
    clothing_item_id: int,
) -> bool:
    """Remove a clothing item association from an owned outfit."""
    require_outfit(db, user_id, outfit_id)
    result = db.execute(
        delete(OutfitItem).where(
            OutfitItem.outfit_id == outfit_id,
            OutfitItem.clothing_item_id == clothing_item_id,
            OutfitItem.user_id == user_id,
        )
    )
    db.flush()
    return bool(result.rowcount)


def replace_outfit_items(
    db: Session,
    user_id: int,
    outfit_id: int,
    clothing_item_ids: list[int],
) -> Outfit:
    """Atomically replace all clothing items associated with an owned outfit."""
    require_outfit(db, user_id, outfit_id)
    validated_ids = _validate_owned_active_items(db, user_id, clothing_item_ids)

    try:
        with db.begin_nested():
            db.execute(
                delete(OutfitItem).where(
                    OutfitItem.outfit_id == outfit_id,
                    OutfitItem.user_id == user_id,
                )
            )
            for item_id in validated_ids:
                db.add(
                    OutfitItem(
                        outfit_id=outfit_id,
                        clothing_item_id=item_id,
                        user_id=user_id,
                    )
                )
            db.flush()
    except IntegrityError as exc:
        raise translate_integrity_error(exc) from exc

    db.expire_all()
    return require_outfit(db, user_id, outfit_id)


def set_outfit_saved(
    db: Session,
    user_id: int,
    outfit_id: int,
    is_saved: bool,
) -> Outfit:
    """Mark an owned outfit as saved or unsaved."""
    outfit = require_outfit(db, user_id, outfit_id)
    outfit.is_saved = bool(is_saved)
    db.flush()
    return outfit


def update_outfit(
    db: Session,
    user_id: int,
    outfit_id: int,
    *,
    name: str | None = None,
    occasion: str | None = None,
    ai_reasoning: str | None = None,
    is_saved: bool | None = None,
) -> Outfit:
    """Update metadata fields on an owned outfit."""
    outfit = require_outfit(db, user_id, outfit_id)
    if name is not None:
        clean_name = name.strip()
        if not clean_name:
            raise InvalidDataError("Outfit name cannot be empty.")
        outfit.name = clean_name
    if occasion is not None:
        outfit.occasion = occasion.strip() if occasion.strip() else None
    if ai_reasoning is not None:
        outfit.ai_reasoning = ai_reasoning
    if is_saved is not None:
        outfit.is_saved = bool(is_saved)
    db.flush()
    return outfit


def delete_outfit(db: Session, user_id: int, outfit_id: int) -> bool:
    """Delete an owned outfit and cascade to outfit_items, feedback, and calendar events."""
    outfit = require_outfit(db, user_id, outfit_id)
    db.delete(outfit)
    db.flush()
    return True


def upsert_outfit_feedback(
    db: Session,
    user_id: int,
    outfit_id: int,
    *,
    rating: int,
    comments: str | None = None,
) -> OutfitFeedback:
    """Create or update a user's feedback (rating 1..5) for an owned outfit."""
    if rating < 1 or rating > 5:
        raise InvalidDataError("Outfit rating must be between 1 and 5.")
    require_outfit(db, user_id, outfit_id)

    feedback = get_outfit_feedback(db, user_id, outfit_id)
    if feedback is None:
        feedback = OutfitFeedback(
            user_id=user_id,
            outfit_id=outfit_id,
            rating=rating,
            comments=comments,
        )
        db.add(feedback)
    else:
        feedback.rating = rating
        if comments is not None:
            feedback.comments = comments

    try:
        db.flush()
    except IntegrityError as exc:
        raise translate_integrity_error(exc) from exc
    return feedback


def get_outfit_feedback(
    db: Session,
    user_id: int,
    outfit_id: int,
) -> OutfitFeedback | None:
    """Retrieve a user's feedback for a specific owned outfit."""
    stmt = select(OutfitFeedback).where(
        OutfitFeedback.user_id == user_id,
        OutfitFeedback.outfit_id == outfit_id,
    )
    return db.scalars(stmt).first()


def list_recent_outfit_feedback(
    db: Session,
    user_id: int,
    *,
    limit: int = 10,
    offset: int = 0,
) -> list[OutfitFeedback]:
    """Retrieve recent outfit feedback submitted by ``user_id``."""
    bounded_limit, bounded_offset = normalize_pagination(limit, offset)
    stmt = (
        select(OutfitFeedback)
        .where(OutfitFeedback.user_id == user_id)
        .order_by(OutfitFeedback.updated_at.desc(), OutfitFeedback.id.desc())
        .limit(bounded_limit)
        .offset(bounded_offset)
    )
    return list(db.scalars(stmt).all())
