"""Business logic for the authenticated user's digital wardrobe."""

from __future__ import annotations

from fastapi import status
from sqlalchemy.orm import Session

from app.db.exceptions import InvalidDataError
from app.modules.closet.closet_validation import (
    ClosetItemVisionAnalyzeRequest,
    ClosetItemVisionAnalyzeResponse,
    ClosetVisionClothingItem,
    ClothingItemMediaUpdate,
)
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
from app.services.ai_client_service import (
    AIProviderInvocationError,
    AIProviderNotConfiguredError,
    AIProviderTimeoutError,
    AIServiceClientProtocol,
    get_ai_service_client,
)
from app.services.database_service import transaction_scope
from app.services.image_storage_service import (
    authorize_user_image_reference,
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


def analyze_user_closet_item_image(
    db: Session,
    user_id: int,
    item_id: int,
    payload: ClosetItemVisionAnalyzeRequest,
    *,
    ai_client: AIServiceClientProtocol | None = None,
) -> ClosetItemVisionAnalyzeResponse:
    """Authorize an owned item image and invoke the standalone AI vision service."""
    item = require_clothing_item(db, user_id, item_id, include_inactive=False)
    candidate_url = payload.image_url if payload.image_url is not None else item.image_url
    if not candidate_url:
        raise InvalidDataError("Clothing item does not have an image_url to analyze.")

    authorized_url = authorize_user_image_reference(db, user_id, candidate_url)
    if not authorized_url:
        raise InvalidDataError("A valid image_url is required for vision analysis.")

    client = ai_client or get_ai_service_client()
    if not client.is_configured():
        raise APIError(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI vision service is not configured.",
            error_code="ai_service_not_configured",
        )

    try:
        vision_res = client.analyze_vision(prompt=payload.prompt, image_url=authorized_url)
    except AIProviderNotConfiguredError as exc:
        raise APIError(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI vision service is not configured.",
            error_code="ai_service_not_configured",
        ) from exc
    except AIProviderTimeoutError as exc:
        raise APIError(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="AI vision request timed out.",
            error_code="ai_service_timeout",
        ) from exc
    except AIProviderInvocationError as exc:
        raise APIError(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI vision service is temporarily unavailable.",
            error_code="ai_service_unavailable",
        ) from exc

    saved = False
    if payload.save_description:
        with transaction_scope(db):
            update_clothing_media(db, user_id, item_id, ai_description=vision_res.description)
        saved = True

    return ClosetItemVisionAnalyzeResponse(
        item_id=item_id,
        description=vision_res.description,
        items=[
            ClosetVisionClothingItem(
                category=entry.category,
                visible_color=entry.visible_color,
                pattern=entry.pattern,
                visible_details=entry.visible_details,
            )
            for entry in vision_res.items
        ],
        uncertainties=list(vision_res.uncertainties),
        model=vision_res.model,
        saved_to_item=saved,
    )
