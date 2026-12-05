"""Repository operations for shopping products catalog and user wishlists."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import delete, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.db.exceptions import (
    DuplicateRecordError,
    InvalidDataError,
    OwnershipViolationError,
    RecordNotFoundError,
    escape_like,
    normalize_pagination,
)
from app.modules.auth.repository import require_user_by_id
from app.modules.preferences.models import Brand
from app.modules.preferences.repository import validate_budget_and_currency
from app.modules.shopping.models import Product, WishlistItem
from app.services.database_service import translate_integrity_error


def get_product(
    db: Session,
    product_id: int,
    *,
    active_only: bool = True,
) -> Product | None:
    """Retrieve a catalog product by ID."""
    stmt = (
        select(Product)
        .options(selectinload(Product.brand))
        .where(Product.id == product_id)
    )
    if active_only:
        stmt = stmt.where(Product.is_active.is_(True))
    return db.scalars(stmt).first()


def list_products(
    db: Session,
    *,
    category: str | None = None,
    brand_id: int | None = None,
    search_query: str | None = None,
    min_price: int | None = None,
    max_price: int | None = None,
    currency: str | None = None,
    active_only: bool = True,
    exclude_demo: bool = False,
    limit: int = 20,
    offset: int = 0,
) -> list[Product]:
    """List catalog products with optional category, brand, search, and price filters.

    Price filtering requires ``currency`` so prices across different currencies
    are never compared without explicit conversion.
    """
    bounded_limit, bounded_offset = normalize_pagination(limit, offset)
    stmt = select(Product).options(selectinload(Product.brand))

    if active_only:
        stmt = stmt.where(Product.is_active.is_(True))
    if exclude_demo:
        stmt = stmt.where(
            or_(Product.source.is_(None), Product.source != "demo_catalog"),
            ~Product.product_url.ilike("%example.com%"),
        )
    if category is not None and category.strip():
        stmt = stmt.where(Product.category.ilike(category.strip()))
    if brand_id is not None:
        stmt = stmt.where(Product.brand_id == brand_id)
    if search_query is not None and search_query.strip():
        pattern = f"%{escape_like(search_query.strip())}%"
        stmt = stmt.where(Product.name.ilike(pattern, escape="\\"))

    if min_price is not None or max_price is not None:
        if currency is None or not currency.strip():
            raise InvalidDataError(
                "Currency must be specified when filtering products by price range."
            )
        clean_currency = validate_budget_and_currency(
            budget_min=min_price,
            budget_max=max_price,
            currency=currency,
        )
        stmt = stmt.where(Product.currency == clean_currency, Product.price.is_not(None))
        if min_price is not None:
            stmt = stmt.where(Product.price >= min_price)
        if max_price is not None:
            stmt = stmt.where(Product.price <= max_price)
    elif currency is not None and currency.strip():
        clean_currency = validate_budget_and_currency(
            budget_min=None,
            budget_max=None,
            currency=currency,
        )
        stmt = stmt.where(Product.currency == clean_currency)

    stmt = (
        stmt.order_by(Product.name.asc(), Product.id.asc())
        .limit(bounded_limit)
        .offset(bounded_offset)
    )
    return list(db.scalars(stmt).all())


def upsert_product(
    db: Session,
    *,
    name: str,
    category: str,
    product_url: str,
    brand_id: int | None = None,
    description: str | None = None,
    price: int | None = None,
    currency: str = "INR",
    image_url: str | None = None,
    source: str | None = None,
    last_verified_at: datetime | None = None,
    is_active: bool = True,
    trusted_internal: bool = True,
) -> Product:
    """Create or update a catalog product deduplicated by ``product_url``.

    Intended strictly for trusted internal catalog seeding/sync operations.
    """
    if not trusted_internal:
        raise OwnershipViolationError("Catalog product writes require trusted internal access.")

    clean_name = name.strip()
    clean_category = category.strip()
    clean_url = product_url.strip()
    if not clean_name or not clean_category or not clean_url:
        raise InvalidDataError("Product name, category, and product_url are required.")

    clean_currency = validate_budget_and_currency(
        budget_min=price,
        budget_max=None,
        currency=currency,
    )
    if brand_id is not None and db.get(Brand, brand_id) is None:
        raise RecordNotFoundError("Referenced brand not found.")

    product = db.scalars(select(Product).where(Product.product_url == clean_url)).first()
    if product is None:
        product = Product(
            brand_id=brand_id,
            name=clean_name,
            category=clean_category,
            description=description,
            price=price,
            currency=clean_currency,
            product_url=clean_url,
            image_url=image_url,
            source=source,
            last_verified_at=last_verified_at,
            is_active=bool(is_active),
        )
        db.add(product)
    else:
        product.brand_id = brand_id
        product.name = clean_name
        product.category = clean_category
        product.description = description
        product.price = price
        product.currency = clean_currency
        product.image_url = image_url
        product.source = source
        product.last_verified_at = last_verified_at
        product.is_active = bool(is_active)

    try:
        db.flush()
    except IntegrityError as exc:
        raise translate_integrity_error(exc) from exc
    return product


def add_to_wishlist(db: Session, user_id: int, product_id: int) -> WishlistItem:
    """Add an active catalog product to a user's wishlist, rejecting duplicates."""
    require_user_by_id(db, user_id)
    product = get_product(db, product_id, active_only=True)
    if product is None:
        raise RecordNotFoundError("Active product not found.")

    existing = db.scalars(
        select(WishlistItem).where(
            WishlistItem.user_id == user_id,
            WishlistItem.product_id == product_id,
        )
    ).first()
    if existing is not None:
        raise DuplicateRecordError("Product is already in the user's wishlist.")

    item = WishlistItem(user_id=user_id, product_id=product_id)
    db.add(item)
    db.flush()
    return item


def remove_from_wishlist(db: Session, user_id: int, product_id: int) -> bool:
    """Remove a product from a user's wishlist."""
    result = db.execute(
        delete(WishlistItem).where(
            WishlistItem.user_id == user_id,
            WishlistItem.product_id == product_id,
        )
    )
    db.flush()
    return bool(result.rowcount)


def list_wishlist(
    db: Session,
    user_id: int,
    *,
    limit: int = 20,
    offset: int = 0,
) -> list[Product]:
    """List active products saved in a user's wishlist."""
    bounded_limit, bounded_offset = normalize_pagination(limit, offset)
    stmt = (
        select(Product)
        .options(selectinload(Product.brand))
        .join(WishlistItem, WishlistItem.product_id == Product.id)
        .where(WishlistItem.user_id == user_id, Product.is_active.is_(True))
        .order_by(WishlistItem.created_at.desc(), Product.id.asc())
        .limit(bounded_limit)
        .offset(bounded_offset)
    )
    return list(db.scalars(stmt).all())
