"""Business logic for the authenticated user's shopping list."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.modules.shopping.models import WishlistItem
from app.modules.shopping.repository import (
    add_to_wishlist,
    delete_wishlist_item,
    list_wishlist_items,
    require_wishlist_item,
    update_wishlist_item,
)
from app.modules.shopping.shopping_validation import (
    ShoppingItemCreateRequest,
    ShoppingItemStatus,
    ShoppingItemUpdateRequest,
)
from app.services.database_service import transaction_scope


def add_user_shopping_item(
    db: Session,
    user_id: int,
    payload: ShoppingItemCreateRequest,
) -> WishlistItem:
    """Add an active catalog product to ``user_id``'s shopping list."""
    with transaction_scope(db):
        item = add_to_wishlist(
            db,
            user_id,
            payload.product_id,
            notes=payload.notes,
            status=payload.status,
        )
    return require_wishlist_item(db, user_id, item.product_id)


def list_user_shopping_items(
    db: Session,
    user_id: int,
    *,
    status: ShoppingItemStatus | None = None,
    category: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> list[WishlistItem]:
    """Retrieve ``user_id``'s shopping list with optional status/category filters."""
    return list_wishlist_items(
        db,
        user_id,
        status=status,
        category=category,
        limit=limit,
        offset=offset,
    )


def get_user_shopping_item(
    db: Session,
    user_id: int,
    product_id: int,
) -> WishlistItem:
    """Retrieve a single shopping list item owned by ``user_id``."""
    return require_wishlist_item(db, user_id, product_id)


def update_user_shopping_item(
    db: Session,
    user_id: int,
    product_id: int,
    payload: ShoppingItemUpdateRequest,
) -> WishlistItem:
    """Update notes and/or status on an owned shopping list item."""
    updates = payload.model_dump(exclude_unset=True)
    clear_notes = "notes" in updates and (
        updates["notes"] is None or not updates["notes"].strip()
    )
    with transaction_scope(db):
        update_wishlist_item(
            db,
            user_id,
            product_id,
            notes=updates.get("notes"),
            clear_notes=clear_notes,
            status=updates.get("status"),
        )
    return require_wishlist_item(db, user_id, product_id)


def update_user_shopping_item_status(
    db: Session,
    user_id: int,
    product_id: int,
    status: ShoppingItemStatus,
) -> WishlistItem:
    """Mark an owned shopping list item as purchased or pending."""
    with transaction_scope(db):
        update_wishlist_item(db, user_id, product_id, status=status)
    return require_wishlist_item(db, user_id, product_id)


def delete_user_shopping_item(
    db: Session,
    user_id: int,
    product_id: int,
) -> None:
    """Remove an owned item from ``user_id``'s shopping list."""
    with transaction_scope(db):
        delete_wishlist_item(db, user_id, product_id)
