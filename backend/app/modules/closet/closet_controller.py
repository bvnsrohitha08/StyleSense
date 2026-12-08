"""Controller handlers for digital wardrobe endpoints."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.modules.closet.closet_service import (
    analyze_user_closet_item_image,
    create_user_closet_item,
    delete_user_closet_item,
    get_user_closet_item,
    get_user_closet_item_image,
    list_user_closet_items,
    update_user_closet_item,
    update_user_closet_item_media,
    upload_user_closet_item_image,
)
from app.modules.closet.closet_validation import (
    ClosetItemVisionAnalyzeRequest,
    ClosetItemVisionAnalyzeResponse,
    ClothingItemMediaUpdate,
)
from app.schemas.common import (
    ClothingItemCreate,
    ClothingItemResponse,
    ClothingItemUpdate,
    PaginatedResponse,
)


def list_closet_items_controller(
    db: Session,
    user_id: int,
    *,
    category: str | None,
    subcategory: str | None,
    color: str | None,
    fabric: str | None,
    size: str | None,
    brand_id: int | None,
    tag: str | None,
    occasion: str | None,
    season: str | None,
    search: str | None,
    limit: int,
    offset: int,
) -> PaginatedResponse[ClothingItemResponse]:
    records = list_user_closet_items(
        db,
        user_id,
        category=category,
        subcategory=subcategory,
        color=color,
        fabric=fabric,
        size=size,
        brand_id=brand_id,
        tag=tag,
        occasion=occasion,
        season=season,
        search=search,
        limit=limit,
        offset=offset,
    )
    items = [ClothingItemResponse.model_validate(record) for record in records]
    return PaginatedResponse(items=items, limit=limit, offset=offset, count=len(items))


def create_closet_item_controller(
    db: Session,
    user_id: int,
    payload: ClothingItemCreate,
) -> ClothingItemResponse:
    item = create_user_closet_item(db, user_id, payload)
    return ClothingItemResponse.model_validate(item)


def get_closet_item_controller(
    db: Session,
    user_id: int,
    item_id: int,
) -> ClothingItemResponse:
    item = get_user_closet_item(db, user_id, item_id)
    return ClothingItemResponse.model_validate(item)


def update_closet_item_controller(
    db: Session,
    user_id: int,
    item_id: int,
    payload: ClothingItemUpdate,
) -> ClothingItemResponse:
    item = update_user_closet_item(db, user_id, item_id, payload)
    return ClothingItemResponse.model_validate(item)


def update_closet_item_media_controller(
    db: Session,
    user_id: int,
    item_id: int,
    payload: ClothingItemMediaUpdate,
) -> ClothingItemResponse:
    item = update_user_closet_item_media(db, user_id, item_id, payload)
    return ClothingItemResponse.model_validate(item)


def upload_closet_item_image_controller(
    db: Session,
    user_id: int,
    item_id: int,
    *,
    data: bytes,
    content_type: str | None,
) -> ClothingItemResponse:
    item = upload_user_closet_item_image(
        db,
        user_id,
        item_id,
        data=data,
        content_type=content_type,
    )
    return ClothingItemResponse.model_validate(item)


def get_closet_item_image_controller(
    db: Session,
    user_id: int,
    item_id: int,
) -> tuple[bytes, str]:
    return get_user_closet_item_image(db, user_id, item_id)


def delete_closet_item_controller(
    db: Session,
    user_id: int,
    item_id: int,
) -> ClothingItemResponse:
    item = delete_user_closet_item(db, user_id, item_id)
    return ClothingItemResponse.model_validate(item)


def analyze_closet_item_vision_controller(
    db: Session,
    user_id: int,
    item_id: int,
    payload: ClosetItemVisionAnalyzeRequest,
) -> ClosetItemVisionAnalyzeResponse:
    return analyze_user_closet_item_image(db, user_id, item_id, payload)
