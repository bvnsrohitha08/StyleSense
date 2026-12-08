"""Repository operations for shopping products catalog and user wishlists."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Text, cast, delete, func, or_, select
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
from app.modules.shopping.models import Product, SavedShoppingConcept, WishlistItem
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
    merchant: str | None = None,
    color: str | None = None,
    aesthetic: str | None = None,
    search_query: str | None = None,
    min_price: int | None = None,
    max_price: int | None = None,
    currency: str | None = None,
    active_only: bool = True,
    exclude_demo: bool = False,
    verified_only: bool = False,
    limit: int = 20,
    offset: int = 0,
) -> list[Product]:
    """List catalog products with optional category, brand, merchant, color, aesthetic, search, and price filters.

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
    if verified_only:
        stmt = stmt.where(Product.last_verified_at.is_not(None))
    if category is not None and category.strip():
        stmt = stmt.where(Product.category.ilike(category.strip()))
    if brand_id is not None:
        stmt = stmt.where(Product.brand_id == brand_id)
    if merchant is not None and merchant.strip():
        stmt = stmt.where(func.lower(Product.merchant) == merchant.strip().lower())
    if color is not None and color.strip():
        color_pattern = f"%{escape_like(color.strip())}%"
        stmt = stmt.where(Product.color.ilike(color_pattern, escape="\\"))
    if aesthetic is not None and aesthetic.strip():
        aesthetic_pattern = f'%"{escape_like(aesthetic.strip().lower())}"%'
        stmt = stmt.where(
            func.lower(cast(Product.aesthetic_tags, Text)).like(
                aesthetic_pattern,
                escape="\\",
            )
        )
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
    external_product_id: str | None = None,
    merchant: str | None = None,
    availability: str | None = None,
    color: str | None = None,
    aesthetic_tags: list[str] | None = None,
    description: str | None = None,
    price: int | None = None,
    price_max: int | None = None,
    price_precision: str | None = None,
    currency: str = "INR",
    image_url: str | None = None,
    source: str | None = None,
    last_verified_at: datetime | None = None,
    is_active: bool = True,
    trusted_internal: bool = True,
) -> Product:
    """Create or update a catalog product deduplicated by ``(merchant, external_product_id)`` or ``product_url``.

    Preserves primary key IDs and wishlist references across refreshes.
    Intended strictly for trusted internal catalog seeding/sync operations.
    """
    if not trusted_internal:
        raise OwnershipViolationError("Catalog product writes require trusted internal access.")

    clean_name = name.strip()
    clean_category = category.strip()
    clean_url = product_url.strip()
    if not clean_name or not clean_category or not clean_url:
        raise InvalidDataError("Product name, category, and product_url are required.")

    clean_ext_id = external_product_id.strip() if external_product_id and external_product_id.strip() else None
    clean_merchant = merchant.strip().lower() if merchant and merchant.strip() else None
    clean_availability = availability.strip().lower() if availability and availability.strip() else None
    if clean_availability is not None and clean_availability not in ("in_stock", "out_of_stock", "unknown"):
        raise InvalidDataError("availability must be 'in_stock', 'out_of_stock', or 'unknown'.")

    clean_precision = price_precision.strip().lower() if price_precision and price_precision.strip() else None
    if clean_precision is not None and clean_precision not in ("exact", "starting_from", "range", "unknown"):
        raise InvalidDataError("price_precision must be 'exact', 'starting_from', 'range', or 'unknown'.")
    if price_max is not None:
        if price_max < 0:
            raise InvalidDataError("price_max must be non-negative.")
        if price is not None and price_max < price:
            raise InvalidDataError("price_max must be greater than or equal to price.")

    clean_color = color.strip() if color and color.strip() else None
    clean_tags = [tag.strip() for tag in (aesthetic_tags or []) if isinstance(tag, str) and tag.strip()]

    clean_currency = validate_budget_and_currency(
        budget_min=price,
        budget_max=price_max,
        currency=currency,
    )
    if brand_id is not None and db.get(Brand, brand_id) is None:
        raise RecordNotFoundError("Referenced brand not found.")

    product: Product | None = None
    if clean_merchant is not None and clean_ext_id is not None:
        product = db.scalars(
            select(Product).where(
                Product.merchant == clean_merchant,
                Product.external_product_id == clean_ext_id,
            )
        ).first()
    if product is None:
        product = db.scalars(select(Product).where(Product.product_url == clean_url)).first()

    if product is None:
        product = Product(
            brand_id=brand_id,
            external_product_id=clean_ext_id,
            merchant=clean_merchant,
            availability=clean_availability,
            name=clean_name,
            category=clean_category,
            color=clean_color,
            aesthetic_tags=clean_tags,
            description=description,
            price=price,
            price_max=price_max,
            price_precision=clean_precision,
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
        product.external_product_id = clean_ext_id
        product.merchant = clean_merchant
        product.availability = clean_availability
        product.name = clean_name
        product.category = clean_category
        product.color = clean_color
        product.aesthetic_tags = clean_tags
        product.description = description
        product.price = price
        product.price_max = price_max
        product.price_precision = clean_precision
        product.currency = clean_currency
        product.product_url = clean_url
        product.image_url = image_url
        product.source = source
        product.last_verified_at = last_verified_at
        product.is_active = bool(is_active)

    try:
        db.flush()
    except IntegrityError as exc:
        raise translate_integrity_error(exc) from exc
    return product


VALID_SHOPPING_STATUSES = ("pending", "purchased")
MAX_WISHLIST_NOTES_LENGTH = 2000


def _normalize_shopping_status(status: str) -> str:
    if not isinstance(status, str):
        raise InvalidDataError("Shopping item status must be 'pending' or 'purchased'.")
    clean = status.strip().lower()
    if clean not in VALID_SHOPPING_STATUSES:
        raise InvalidDataError("Shopping item status must be 'pending' or 'purchased'.")
    return clean


def _normalize_notes(notes: str | None) -> str | None:
    if notes is None:
        return None
    if not isinstance(notes, str):
        raise InvalidDataError("Wishlist notes must be a string.")
    clean = notes.strip()
    if len(clean) > MAX_WISHLIST_NOTES_LENGTH:
        raise InvalidDataError(
            f"Wishlist notes must not exceed {MAX_WISHLIST_NOTES_LENGTH} characters."
        )
    return clean or None


def add_to_wishlist(
    db: Session,
    user_id: int,
    product_id: int,
    *,
    notes: str | None = None,
    status: str = "pending",
) -> WishlistItem:
    """Add an active catalog product to a user's shopping/wishlist, rejecting duplicates."""
    clean_notes = _normalize_notes(notes)
    clean_status = _normalize_shopping_status(status)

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
        raise DuplicateRecordError("Product is already in the user's shopping list.")

    item = WishlistItem(
        user_id=user_id,
        product_id=product_id,
        notes=clean_notes,
        status=clean_status,
    )
    db.add(item)
    try:
        db.flush()
    except IntegrityError as exc:
        raise translate_integrity_error(exc) from exc
    return require_wishlist_item(db, user_id, product_id)


def get_wishlist_item(
    db: Session,
    user_id: int,
    product_id: int,
) -> WishlistItem | None:
    """Retrieve a shopping/wishlist entry owned by ``user_id`` with its associated product."""
    stmt = (
        select(WishlistItem)
        .options(selectinload(WishlistItem.product).selectinload(Product.brand))
        .join(Product, Product.id == WishlistItem.product_id)
        .where(
            WishlistItem.user_id == user_id,
            WishlistItem.product_id == product_id,
        )
    )
    return db.scalars(stmt).first()


def require_wishlist_item(
    db: Session,
    user_id: int,
    product_id: int,
) -> WishlistItem:
    """Retrieve an owned shopping/wishlist entry or raise ``RecordNotFoundError``."""
    item = get_wishlist_item(db, user_id, product_id)
    if item is None:
        raise RecordNotFoundError("Shopping item not found.")
    return item


def list_wishlist_items(
    db: Session,
    user_id: int,
    *,
    status: str | None = None,
    category: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> list[WishlistItem]:
    """List shopping/wishlist entries owned by ``user_id`` with product details."""
    bounded_limit, bounded_offset = normalize_pagination(limit, offset)
    stmt = (
        select(WishlistItem)
        .options(selectinload(WishlistItem.product).selectinload(Product.brand))
        .join(Product, Product.id == WishlistItem.product_id)
        .where(WishlistItem.user_id == user_id)
    )
    if status is not None and status.strip():
        stmt = stmt.where(WishlistItem.status == _normalize_shopping_status(status))
    if category is not None and category.strip():
        stmt = stmt.where(Product.category.ilike(category.strip()))

    stmt = (
        stmt.order_by(WishlistItem.created_at.desc(), WishlistItem.product_id.asc())
        .limit(bounded_limit)
        .offset(bounded_offset)
    )
    return list(db.scalars(stmt).all())


def update_wishlist_item(
    db: Session,
    user_id: int,
    product_id: int,
    *,
    notes: str | None = None,
    clear_notes: bool = False,
    status: str | None = None,
) -> WishlistItem:
    """Update notes and/or status on an owned shopping/wishlist entry."""
    item = require_wishlist_item(db, user_id, product_id)
    if clear_notes:
        item.notes = None
    elif notes is not None:
        item.notes = _normalize_notes(notes)
    if status is not None:
        item.status = _normalize_shopping_status(status)

    try:
        db.flush()
    except IntegrityError as exc:
        raise translate_integrity_error(exc) from exc
    return require_wishlist_item(db, user_id, product_id)


def delete_wishlist_item(db: Session, user_id: int, product_id: int) -> bool:
    """Delete an owned shopping/wishlist entry or raise ``RecordNotFoundError``."""
    item = require_wishlist_item(db, user_id, product_id)
    db.delete(item)
    db.flush()
    return True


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


MAX_CONCEPT_NOTES_LENGTH = 1000
VALID_CONCEPT_PRIORITIES = ("high", "medium", "low")


def _normalize_concept_key(title: str, category: str) -> str:
    raw = f"{category.strip().lower()}|{title.strip().lower()}"
    chars = [ch if ch.isalnum() or ch == "|" else "-" for ch in raw]
    compact = "".join(chars)
    while "--" in compact:
        compact = compact.replace("--", "-")
    return compact.strip("-")[:120] or "concept"


def save_shopping_concept(
    db: Session,
    user_id: int,
    *,
    title: str,
    category: str,
    priority: str = "medium",
    suggested_colors: list[str] | None = None,
    occasions: list[str] | None = None,
    rationale: str | None = None,
    search_keywords: str,
    suggested_budget_min: int | None = None,
    suggested_budget_max: int | None = None,
    currency: str = "INR",
    compatible_item_ids: list[int] | None = None,
    notes: str | None = None,
) -> SavedShoppingConcept:
    """Idempotently save a personalized shopping idea scoped strictly to ``user_id``."""
    require_user_by_id(db, user_id)
    clean_title = title.strip()[:200]
    clean_cat = category.strip().lower()[:80]
    clean_kw = search_keywords.strip()[:160]
    if not clean_title or not clean_cat or not clean_kw:
        raise InvalidDataError("Concept title, category, and search_keywords are required.")

    clean_priority = (priority or "medium").strip().lower()
    if clean_priority not in VALID_CONCEPT_PRIORITIES:
        raise InvalidDataError("priority must be 'high', 'medium', or 'low'.")

    clean_currency = validate_budget_and_currency(
        budget_min=suggested_budget_min,
        budget_max=suggested_budget_max,
        currency=currency,
    )
    clean_notes = notes.strip()[:MAX_CONCEPT_NOTES_LENGTH] if isinstance(notes, str) and notes.strip() else None
    clean_colors = [c.strip()[:50] for c in (suggested_colors or []) if isinstance(c, str) and c.strip()][:5]
    clean_occasions = [o.strip()[:60] for o in (occasions or []) if isinstance(o, str) and o.strip()][:5]
    clean_cids = [
        int(cid)
        for cid in (compatible_item_ids or [])
        if isinstance(cid, int) and not isinstance(cid, bool) and cid >= 1
    ][:20]
    concept_key = _normalize_concept_key(clean_title, clean_cat)

    existing = db.scalars(
        select(SavedShoppingConcept).where(
            SavedShoppingConcept.user_id == user_id,
            SavedShoppingConcept.concept_key == concept_key,
        )
    ).first()

    if existing is None:
        record = SavedShoppingConcept(
            user_id=user_id,
            concept_key=concept_key,
            title=clean_title,
            category=clean_cat,
            priority=clean_priority,
            suggested_colors=clean_colors,
            occasions=clean_occasions,
            rationale=rationale.strip()[:2000] if isinstance(rationale, str) and rationale.strip() else None,
            search_keywords=clean_kw,
            suggested_budget_min=suggested_budget_min,
            suggested_budget_max=suggested_budget_max,
            currency=clean_currency,
            compatible_item_ids=clean_cids,
            notes=clean_notes,
        )
        db.add(record)
    else:
        existing.priority = clean_priority
        existing.suggested_colors = clean_colors
        existing.occasions = clean_occasions
        existing.rationale = (
            rationale.strip()[:2000] if isinstance(rationale, str) and rationale.strip() else existing.rationale
        )
        existing.search_keywords = clean_kw
        existing.suggested_budget_min = suggested_budget_min
        existing.suggested_budget_max = suggested_budget_max
        existing.currency = clean_currency
        existing.compatible_item_ids = clean_cids
        if clean_notes is not None:
            existing.notes = clean_notes
        record = existing

    try:
        db.flush()
    except IntegrityError as exc:
        raise translate_integrity_error(exc) from exc
    return record


def list_saved_shopping_concepts(
    db: Session,
    user_id: int,
    *,
    limit: int = 50,
    offset: int = 0,
) -> list[SavedShoppingConcept]:
    """List saved shopping concepts owned strictly by ``user_id``."""
    bounded_limit, bounded_offset = normalize_pagination(limit, offset)
    stmt = (
        select(SavedShoppingConcept)
        .where(SavedShoppingConcept.user_id == user_id)
        .order_by(SavedShoppingConcept.created_at.desc(), SavedShoppingConcept.id.desc())
        .limit(bounded_limit)
        .offset(bounded_offset)
    )
    return list(db.scalars(stmt).all())


def require_saved_shopping_concept(
    db: Session,
    user_id: int,
    concept_id: int,
) -> SavedShoppingConcept:
    """Fetch a single saved shopping concept owned by ``user_id`` or raise ``RecordNotFoundError``."""
    record = db.scalars(
        select(SavedShoppingConcept).where(
            SavedShoppingConcept.id == concept_id,
            SavedShoppingConcept.user_id == user_id,
        )
    ).first()
    if record is None:
        raise RecordNotFoundError("Saved shopping concept not found.")
    return record


def update_saved_shopping_concept(
    db: Session,
    user_id: int,
    concept_id: int,
    *,
    notes: str | None = None,
    clear_notes: bool = False,
) -> SavedShoppingConcept:
    """Update notes on an owned saved shopping concept."""
    record = require_saved_shopping_concept(db, user_id, concept_id)
    if clear_notes:
        record.notes = None
    elif notes is not None:
        clean = notes.strip()
        if len(clean) > MAX_CONCEPT_NOTES_LENGTH:
            raise InvalidDataError(
                f"Concept notes must not exceed {MAX_CONCEPT_NOTES_LENGTH} characters."
            )
        record.notes = clean or None
    db.flush()
    return record


def delete_saved_shopping_concept(
    db: Session,
    user_id: int,
    concept_id: int,
) -> bool:
    """Delete an owned saved shopping concept."""
    record = require_saved_shopping_concept(db, user_id, concept_id)
    db.delete(record)
    db.flush()
    return True
