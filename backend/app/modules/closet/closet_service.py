"""Business logic for the authenticated user's digital wardrobe."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.modules.closet.closet_validation import ClothingItemMediaUpdate
from app.modules.closet.models import ClothingItem
from app.modules.closet.repository import (
    create_clothing_item,
    deactivate_clothing_item,
    list_clothing_items,
    require_clothing_item,
    update_clothing_item,
    update_clothing_media,
)
from app.schemas.common import ClothingItemCreate, ClothingItemUpdate
from app.services.database_service import transaction_scope
from app.services.image_storage_service import upload_clothing_image, validate_image_url


def _clean_tags(tags: list[str] | None) -> list[str] | None:
    if tags is None:
        return None
    return [tag.strip() for tag in tags if tag and tag.strip()]


def list_user_closet_items(
    db: Session,
    user_id: int,
    *,
    category: str | None = None,
    subcategory: str | None = None,
    color: str | None = None,
    fabric: str | None = None,
    size: str | None = None,
    brand_id: int | None = None,
    tag: str | None = None,
    occasion: str | None = None,
    season: str | None = None,
    search: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> list[ClothingItem]:
    """List active wardrobe items owned by ``user_id`` with optional attribute filters."""
    tag_filters = [value.strip() for value in (tag, occasion, season) if value and value.strip()]
    return list_clothing_items(
        db,
        user_id,
        category=category,
        subcategory=subcategory,
        color=color,
        fabric=fabric,
        size=size,
        brand_id=brand_id,
        tags=tag_filters or None,
        search_query=search,
        include_inactive=False,
        limit=limit,
        offset=offset,
    )


def create_user_closet_item(
    db: Session,
    user_id: int,
    payload: ClothingItemCreate,
) -> ClothingItem:
    """Create an active wardrobe item owned by ``user_id``."""
    data = payload.model_dump()
    data["image_url"] = validate_image_url(data.get("image_url"))
    data["tags"] = _clean_tags(data.get("tags")) or []

    with transaction_scope(db):
        item = create_clothing_item(db, user_id, **data)
    db.refresh(item)
    return item


def get_user_closet_item(db: Session, user_id: int, item_id: int) -> ClothingItem:
    """Retrieve a single active wardrobe item owned by ``user_id``."""
    return require_clothing_item(db, user_id, item_id, include_inactive=False)


def update_user_closet_item(
    db: Session,
    user_id: int,
    item_id: int,
    payload: ClothingItemUpdate,
) -> ClothingItem:
    """Update allowed fields on a wardrobe item owned by ``user_id``."""
    updates = payload.model_dump(exclude_unset=True)
    if "image_url" in updates:
        updates["image_url"] = validate_image_url(updates["image_url"])
    if "tags" in updates:
        updates["tags"] = _clean_tags(updates["tags"]) or []

    with transaction_scope(db):
        item = update_clothing_item(db, user_id, item_id, **updates)
    db.refresh(item)
    return item


def update_user_closet_item_media(
    db: Session,
    user_id: int,
    item_id: int,
    payload: ClothingItemMediaUpdate,
) -> ClothingItem:
    """Update image reference and/or AI description for an owned wardrobe item."""
    require_clothing_item(db, user_id, item_id, include_inactive=False)
    with transaction_scope(db):
        item = update_clothing_media(
            db,
            user_id,
            item_id,
            image_url=payload.image_url,
            ai_description=payload.ai_description,
        )
    db.refresh(item)
    return item


def upload_user_closet_item_image(
    db: Session,
    user_id: int,
    item_id: int,
    *,
    data: bytes,
    content_type: str | None,
) -> ClothingItem:
    """Validate and upload an image for an owned wardrobe item."""
    require_clothing_item(db, user_id, item_id, include_inactive=False)
    image_url = upload_clothing_image(
        data,
        content_type,
        user_id=user_id,
        item_id=item_id,
    )
    with transaction_scope(db):
        item = update_clothing_media(db, user_id, item_id, image_url=image_url)
    db.refresh(item)
    return item


def delete_user_closet_item(db: Session, user_id: int, item_id: int) -> ClothingItem:
    """Soft-delete (deactivate) a wardrobe item owned by ``user_id``."""
    with transaction_scope(db):
        item = deactivate_clothing_item(db, user_id, item_id)
    db.refresh(item)
    return item
