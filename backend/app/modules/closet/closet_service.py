"""Business logic for the authenticated user's digital wardrobe."""

from __future__ import annotations

from fastapi import status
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
from app.services.image_storage_service import (
    delete_managed_clothing_image,
    fetch_managed_clothing_image_bytes,
    parse_managed_cloudinary_ref,
    upload_clothing_image,
    validate_image_url,
)
from app.utils.api_error import APIError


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
    previous_image_url: str | None = None
    if "image_url" in updates:
        updates["image_url"] = validate_image_url(updates["image_url"])
        existing = require_clothing_item(db, user_id, item_id, include_inactive=False)
        previous_image_url = existing.image_url
    if "tags" in updates:
        updates["tags"] = _clean_tags(updates["tags"]) or []

    with transaction_scope(db):
        item = update_clothing_item(db, user_id, item_id, **updates)
    db.refresh(item)

    if "image_url" in updates and previous_image_url and previous_image_url != item.image_url:
        delete_managed_clothing_image(previous_image_url)

    return item


def update_user_closet_item_media(
    db: Session,
    user_id: int,
    item_id: int,
    payload: ClothingItemMediaUpdate,
) -> ClothingItem:
    """Update image reference and/or AI description for an owned wardrobe item."""
    existing = require_clothing_item(db, user_id, item_id, include_inactive=False)
    previous_image_url = existing.image_url

    fields_set = payload.model_fields_set
    media_updates: dict[str, str | None] = {}
    if "image_url" in fields_set:
        media_updates["image_url"] = payload.image_url
    if "ai_description" in fields_set:
        media_updates["ai_description"] = payload.ai_description

    if media_updates:
        with transaction_scope(db):
            item = update_clothing_item(db, user_id, item_id, **media_updates)
        db.refresh(item)
    else:
        item = existing

    if "image_url" in fields_set and previous_image_url and previous_image_url != item.image_url:
        delete_managed_clothing_image(previous_image_url)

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
    existing = require_clothing_item(db, user_id, item_id, include_inactive=False)
    previous_image_url = existing.image_url

    image_url = upload_clothing_image(
        data,
        content_type,
        user_id=user_id,
        item_id=item_id,
    )

    try:
        with transaction_scope(db):
            item = update_clothing_media(db, user_id, item_id, image_url=image_url)
    except Exception:
        # Avoid orphaned Cloudinary assets when DB persistence fails
        delete_managed_clothing_image(image_url)
        raise

    db.refresh(item)

    if previous_image_url and previous_image_url != image_url:
        delete_managed_clothing_image(previous_image_url)

    return item


def get_user_closet_item_image(
    db: Session,
    user_id: int,
    item_id: int,
) -> tuple[bytes, str]:
    """Retrieve authenticated raw image bytes for an owned wardrobe item."""
    item = require_clothing_item(db, user_id, item_id, include_inactive=False)
    if not item.image_url:
        raise APIError(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Clothing item does not have an uploaded image.",
            error_code="image_not_found",
        )
    if parse_managed_cloudinary_ref(item.image_url) is None:
        raise APIError(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Managed image asset is not available for this clothing item.",
            error_code="image_not_found",
        )
    return fetch_managed_clothing_image_bytes(item.image_url)


def delete_user_closet_item(db: Session, user_id: int, item_id: int) -> ClothingItem:
    """Soft-delete (deactivate) a wardrobe item owned by ``user_id``."""
    existing = require_clothing_item(db, user_id, item_id, include_inactive=False)
    previous_image_url = existing.image_url

    with transaction_scope(db):
        item = deactivate_clothing_item(db, user_id, item_id)
    db.refresh(item)

    if previous_image_url:
        delete_managed_clothing_image(previous_image_url)

    return item
