"""Controller handlers for user shopping list endpoints."""

from __future__ import annotations

from typing import Literal, cast

from sqlalchemy.orm import Session

from app.modules.shopping.models import WishlistItem
from app.modules.shopping.shopping_service import (
    add_user_shopping_item,
    delete_user_shopping_item,
    get_user_shopping_item,
    list_user_shopping_items,
    update_user_shopping_item,
    update_user_shopping_item_status,
)
from app.modules.shopping.shopping_validation import (
    ShoppingItemCreateRequest,
    ShoppingItemResponse,
    ShoppingItemStatus,
    ShoppingItemStatusRequest,
    ShoppingItemUpdateRequest,
)
from app.schemas.common import MessageResponse, PaginatedResponse


def _serialize_shopping_item(item: WishlistItem) -> ShoppingItemResponse:
    product = item.product
    source = (product.source or "").strip().lower()
    url = (product.product_url or "").strip().lower()
    is_demo = source == "demo_catalog" or "example.com" in url
    is_verified = (product.last_verified_at is not None) and (not is_demo)
    status_value = cast(
        Literal["pending", "purchased"],
        item.status if item.status in ("pending", "purchased") else "pending",
    )
    return ShoppingItemResponse(
        product_id=item.product_id,
        brand_id=product.brand_id,
        name=product.name,
        category=product.category,
        description=product.description,
        price=product.price,
        currency=product.currency,
        product_url=product.product_url,
        image_url=product.image_url,
        source=product.source,
        is_demonstration=is_demo,
        is_verified=is_verified,
        notes=item.notes,
        status=status_value,
        created_at=item.created_at,
        updated_at=item.updated_at,
    )


def add_shopping_item_controller(
    db: Session,
    user_id: int,
    payload: ShoppingItemCreateRequest,
) -> ShoppingItemResponse:
    item = add_user_shopping_item(db, user_id, payload)
    return _serialize_shopping_item(item)


def list_shopping_items_controller(
    db: Session,
    user_id: int,
    *,
    status: ShoppingItemStatus | None,
    category: str | None,
    limit: int,
    offset: int,
) -> PaginatedResponse[ShoppingItemResponse]:
    records = list_user_shopping_items(
        db,
        user_id,
        status=status,
        category=category,
        limit=limit,
        offset=offset,
    )
    items = [_serialize_shopping_item(record) for record in records]
    return PaginatedResponse(items=items, limit=limit, offset=offset, count=len(items))


def get_shopping_item_controller(
    db: Session,
    user_id: int,
    product_id: int,
) -> ShoppingItemResponse:
    item = get_user_shopping_item(db, user_id, product_id)
    return _serialize_shopping_item(item)


def update_shopping_item_controller(
    db: Session,
    user_id: int,
    product_id: int,
    payload: ShoppingItemUpdateRequest,
) -> ShoppingItemResponse:
    item = update_user_shopping_item(db, user_id, product_id, payload)
    return _serialize_shopping_item(item)


def update_shopping_item_status_controller(
    db: Session,
    user_id: int,
    product_id: int,
    payload: ShoppingItemStatusRequest,
) -> ShoppingItemResponse:
    item = update_user_shopping_item_status(db, user_id, product_id, payload.status)
    return _serialize_shopping_item(item)


def delete_shopping_item_controller(
    db: Session,
    user_id: int,
    product_id: int,
) -> MessageResponse:
    delete_user_shopping_item(db, user_id, product_id)
    return MessageResponse(message="Shopping item removed.")
