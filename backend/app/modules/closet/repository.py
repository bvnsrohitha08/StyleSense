"""Repository operations for the user's digital closet."""

from __future__ import annotations

from typing import Any

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.db.exceptions import InvalidDataError, RecordNotFoundError, escape_like, normalize_pagination
from app.modules.auth.repository import require_user_by_id
from app.modules.closet.models import ClothingItem
from app.modules.preferences.models import Brand
from app.services.database_service import translate_integrity_error

_UPDATABLE_FIELDS = frozenset(
    {
        "name",
        "category",
        "subcategory",
        "color",
        "fabric",
        "brand_id",
        "size",
        "image_url",
        "ai_description",
        "tags",
    }
)


def create_clothing_item(
    db: Session,
    user_id: int,
    *,
    name: str,
    category: str,
    subcategory: str | None = None,
    color: str | None = None,
    fabric: str | None = None,
    brand_id: int | None = None,
    size: str | None = None,
    image_url: str | None = None,
    ai_description: str | None = None,
    tags: list[str] | None = None,
) -> ClothingItem:
    """Create a new active clothing item owned by ``user_id``."""
    require_user_by_id(db, user_id)
    clean_name = name.strip()
    clean_category = category.strip()
    if not clean_name:
        raise InvalidDataError("Clothing item name cannot be empty.")
    if not clean_category:
        raise InvalidDataError("Clothing item category cannot be empty.")

    if brand_id is not None and db.get(Brand, brand_id) is None:
        raise RecordNotFoundError("Referenced brand not found.")

    item = ClothingItem(
        user_id=user_id,
        name=clean_name,
        category=clean_category,
        subcategory=subcategory.strip() if subcategory and subcategory.strip() else None,
        color=color.strip() if color and color.strip() else None,
        fabric=fabric.strip() if fabric and fabric.strip() else None,
        brand_id=brand_id,
        size=size.strip() if size and size.strip() else None,
        image_url=image_url.strip() if image_url and image_url.strip() else None,
        ai_description=ai_description,
        tags=list(tags) if tags is not None else [],
        is_active=True,
    )
    db.add(item)
    try:
        db.flush()
    except IntegrityError as exc:
        raise translate_integrity_error(exc) from exc
    return item


def get_clothing_item(
    db: Session,
    user_id: int,
    item_id: int,
    *,
    include_inactive: bool = False,
) -> ClothingItem | None:
    """Retrieve a clothing item owned by ``user_id``."""
    stmt = (
        select(ClothingItem)
        .options(selectinload(ClothingItem.brand))
        .where(ClothingItem.id == item_id, ClothingItem.user_id == user_id)
    )
    if not include_inactive:
        stmt = stmt.where(ClothingItem.is_active.is_(True))
    return db.scalars(stmt).first()


def require_clothing_item(
    db: Session,
    user_id: int,
    item_id: int,
    *,
    include_inactive: bool = False,
) -> ClothingItem:
    """Retrieve an owned clothing item or raise ``RecordNotFoundError``."""
    item = get_clothing_item(db, user_id, item_id, include_inactive=include_inactive)
    if item is None:
        raise RecordNotFoundError("Clothing item not found.")
    return item


def list_clothing_items(
    db: Session,
    user_id: int,
    *,
    category: str | None = None,
    subcategory: str | None = None,
    color: str | None = None,
    fabric: str | None = None,
    size: str | None = None,
    brand_id: int | None = None,
    tags: list[str] | None = None,
    search_query: str | None = None,
    include_inactive: bool = False,
    limit: int = 20,
    offset: int = 0,
) -> list[ClothingItem]:
    """List a user's wardrobe items with optional filters and deterministic sorting."""
    bounded_limit, bounded_offset = normalize_pagination(limit, offset)
    stmt = (
        select(ClothingItem)
        .options(selectinload(ClothingItem.brand))
        .where(ClothingItem.user_id == user_id)
    )

    if not include_inactive:
        stmt = stmt.where(ClothingItem.is_active.is_(True))
    if category is not None and category.strip():
        stmt = stmt.where(ClothingItem.category.ilike(category.strip()))
    if subcategory is not None and subcategory.strip():
        stmt = stmt.where(ClothingItem.subcategory.ilike(subcategory.strip()))
    if color is not None and color.strip():
        stmt = stmt.where(ClothingItem.color.ilike(color.strip()))
    if fabric is not None and fabric.strip():
        stmt = stmt.where(ClothingItem.fabric.ilike(fabric.strip()))
    if size is not None and size.strip():
        stmt = stmt.where(ClothingItem.size.ilike(size.strip()))
    if brand_id is not None:
        stmt = stmt.where(ClothingItem.brand_id == brand_id)
    if tags:
        for raw_tag in tags:
            clean_tag = raw_tag.strip().lower()
            if clean_tag:
                json_elem = func.json_each(ClothingItem.tags).table_valued("value")
                stmt = stmt.where(
                    select(1)
                    .select_from(json_elem)
                    .where(func.lower(json_elem.c.value) == clean_tag)
                    .exists()
                )
    if search_query is not None and search_query.strip():
        pattern = f"%{escape_like(search_query.strip())}%"
        stmt = stmt.where(ClothingItem.name.ilike(pattern, escape="\\"))

    stmt = (
        stmt.order_by(ClothingItem.created_at.desc(), ClothingItem.id.desc())
        .limit(bounded_limit)
        .offset(bounded_offset)
    )
    return list(db.scalars(stmt).all())


def update_clothing_item(
    db: Session,
    user_id: int,
    item_id: int,
    /,
    **updates: Any,
) -> ClothingItem:
    """Update allowed fields on an owned clothing item.

    Ownership fields (``id``, ``user_id``) cannot be modified via updates.
    """
    forbidden = set(updates.keys()) - _UPDATABLE_FIELDS
    if forbidden:
        raise InvalidDataError(f"Unsupported or protected field(s): {', '.join(sorted(forbidden))}")

    item = require_clothing_item(db, user_id, item_id, include_inactive=True)

    if "brand_id" in updates and updates["brand_id"] is not None:
        if db.get(Brand, updates["brand_id"]) is None:
            raise RecordNotFoundError("Referenced brand not found.")

    for field, value in updates.items():
        if field in {"name", "category"}:
            if not isinstance(value, str) or not value.strip():
                raise InvalidDataError(f"Field '{field}' cannot be empty.")
            setattr(item, field, value.strip())
        elif field == "tags":
            item.tags = list(value) if value is not None else []
        elif isinstance(value, str):
            setattr(item, field, value.strip() if value.strip() else None)
        else:
            setattr(item, field, value)

    try:
        db.flush()
    except IntegrityError as exc:
        raise translate_integrity_error(exc) from exc
    return item


def update_clothing_tags(
    db: Session,
    user_id: int,
    item_id: int,
    tags: list[str],
) -> ClothingItem:
    """Replace tags on an owned clothing item."""
    cleaned = [t.strip() for t in tags if t and t.strip()]
    return update_clothing_item(db, user_id, item_id, tags=cleaned)


def update_clothing_media(
    db: Session,
    user_id: int,
    item_id: int,
    *,
    image_url: str | None = None,
    ai_description: str | None = None,
) -> ClothingItem:
    """Update image reference and/or AI description for an owned clothing item."""
    updates: dict[str, Any] = {}
    if image_url is not None:
        updates["image_url"] = image_url
    if ai_description is not None:
        updates["ai_description"] = ai_description
    if not updates:
        return require_clothing_item(db, user_id, item_id, include_inactive=True)
    return update_clothing_item(db, user_id, item_id, **updates)


def deactivate_clothing_item(db: Session, user_id: int, item_id: int) -> ClothingItem:
    """Soft-delete a clothing item by setting ``is_active = False``."""
    item = require_clothing_item(db, user_id, item_id, include_inactive=True)
    item.is_active = False
    db.flush()
    return item


def restore_clothing_item(db: Session, user_id: int, item_id: int) -> ClothingItem:
    """Restore a soft-deleted clothing item by setting ``is_active = True``."""
    item = require_clothing_item(db, user_id, item_id, include_inactive=True)
    item.is_active = True
    db.flush()
    return item


def count_active_clothing_items(db: Session, user_id: int) -> int:
    """Return the total number of active clothing items owned by ``user_id``."""
    stmt = select(func.count(ClothingItem.id)).where(
        ClothingItem.user_id == user_id,
        ClothingItem.is_active.is_(True),
    )
    return int(db.scalar(stmt) or 0)
