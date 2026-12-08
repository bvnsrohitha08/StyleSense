"""AI-ready user context, wardrobe, feedback, and shopping retrieval services."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db.exceptions import normalize_pagination
from app.modules.calendar.repository import list_events_in_range
from app.modules.closet.repository import list_clothing_items
from app.modules.preferences.repository import get_preferences, list_user_brands
from app.modules.recommendations.models import Outfit, OutfitFeedback, OutfitItem
from app.modules.shopping.models import Product
from app.modules.shopping.repository import list_products
from app.services.user_context_service import get_user_context


def get_wardrobe_for_ai(
    db: Session,
    user_id: int,
    *,
    category: str | None = None,
    subcategory: str | None = None,
    color: str | None = None,
    fabric: str | None = None,
    brand_id: int | None = None,
    tags: list[str] | None = None,
    occasion: str | None = None,
    include_inactive: bool = False,
    limit: int = 50,
    offset: int = 0,
) -> list[dict[str, Any]]:
    """Retrieve owned active wardrobe items with stable IDs for AI outfit generation.

    Excludes private ``image_url`` references and never fabricates items.
    """
    bounded_limit, bounded_offset = normalize_pagination(limit, offset)
    # Fetch up to max page size when tag/occasion post-filtering is requested.
    fetch_limit = 100 if (tags or occasion) else bounded_limit
    fetch_offset = 0 if (tags or occasion) else bounded_offset

    items = list_clothing_items(
        db,
        user_id,
        category=category,
        subcategory=subcategory,
        color=color,
        fabric=fabric,
        brand_id=brand_id,
        include_inactive=include_inactive,
        limit=fetch_limit,
        offset=fetch_offset,
    )

    required_tags = {t.strip().lower() for t in (tags or []) if t and t.strip()}
    occasion_tag = occasion.strip().lower() if occasion and occasion.strip() else None

    filtered: list[dict[str, Any]] = []
    for item in items:
        item_tags_lower = {str(t).strip().lower() for t in (item.tags or [])}
        if required_tags and not required_tags.issubset(item_tags_lower):
            continue
        if occasion_tag:
            text_blob = f"{item.name} {item.category} {item.subcategory or ''} {item.ai_description or ''}".lower()
            if occasion_tag not in item_tags_lower and occasion_tag not in text_blob:
                continue
        filtered.append(
            {
                "id": item.id,
                "name": item.name,
                "category": item.category,
                "subcategory": item.subcategory,
                "color": item.color,
                "fabric": item.fabric,
                "brand": item.brand.name if item.brand is not None else None,
                "size": item.size,
                "tags": list(item.tags or []),
                "ai_description": item.ai_description,
                "is_active": item.is_active,
            }
        )

    if tags or occasion:
        return filtered[bounded_offset : bounded_offset + bounded_limit]
    return filtered


def get_feedback_for_ai(
    db: Session,
    user_id: int,
    *,
    occasion: str | None = None,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """Retrieve bounded outfit feedback enriched with occasion and garment traits."""
    bounded_limit, _ = normalize_pagination(limit, 0)
    stmt = (
        select(OutfitFeedback)
        .options(
            selectinload(OutfitFeedback.outfit)
            .selectinload(Outfit.outfit_items)
            .selectinload(OutfitItem.clothing_item)
        )
        .join(Outfit, Outfit.id == OutfitFeedback.outfit_id)
        .where(OutfitFeedback.user_id == user_id)
    )
    if occasion is not None and occasion.strip():
        stmt = stmt.where(Outfit.occasion.ilike(occasion.strip()))

    stmt = stmt.order_by(
        OutfitFeedback.updated_at.desc(),
        OutfitFeedback.id.desc(),
    ).limit(bounded_limit)

    records = list(db.scalars(stmt).all())
    results: list[dict[str, Any]] = []
    for fb in records:
        outfit = fb.outfit
        characteristics = [
            {
                "category": oi.clothing_item.category,
                "color": oi.clothing_item.color,
                "fabric": oi.clothing_item.fabric,
            }
            for oi in (outfit.outfit_items if outfit is not None else [])
            if oi.clothing_item is not None
        ]
        results.append(
            {
                "outfit_id": fb.outfit_id,
                "occasion": outfit.occasion if outfit is not None else None,
                "rating": fb.rating,
                "comments": fb.comments,
                "clothing_characteristics": characteristics,
                "created_at": fb.created_at.isoformat() if fb.created_at else None,
            }
        )
    return results


def _is_demo_product(product: Product) -> bool:
    source = (product.source or "").strip().lower()
    url = (product.product_url or "").strip().lower()
    return source == "demo_catalog" or "example.com" in url


def get_shopping_candidates_for_ai(
    db: Session,
    user_id: int,
    *,
    category: str | None = None,
    include_demo: bool = False,
    verified_only: bool | None = None,
    respect_budget: bool = True,
    limit: int = 20,
) -> list[dict[str, Any]]:
    """Retrieve active catalog products matching a user's budget and brand preferences.

    Kept strictly separate from owned wardrobe items. Fictional demonstration
    and unverified products are excluded unless ``include_demo=True`` (or
    ``verified_only=False`` is explicitly supplied).
    """
    bounded_limit, _ = normalize_pagination(limit, 0)
    pref = get_preferences(db, user_id)
    preferred_brands = list_user_brands(db, user_id)
    preferred_brand_ids = {b.id for b in preferred_brands}

    min_price = pref.budget_min if (respect_budget and pref is not None) else None
    max_price = pref.budget_max if (respect_budget and pref is not None) else None
    currency = (
        pref.currency
        if (respect_budget and pref is not None and (min_price is not None or max_price is not None))
        else None
    )
    enforce_verified = (not include_demo) if verified_only is None else verified_only

    products = list_products(
        db,
        category=category,
        min_price=min_price,
        max_price=max_price,
        currency=currency,
        active_only=True,
        exclude_demo=not include_demo,
        verified_only=enforce_verified,
        limit=100,
        offset=0,
    )

    # Sort preferred-brand matches first deterministically
    products.sort(
        key=lambda p: (
            0 if p.brand_id in preferred_brand_ids else 1,
            p.name.lower(),
            p.id,
        )
    )

    candidates: list[dict[str, Any]] = []
    for product in products[:bounded_limit]:
        is_demo = _is_demo_product(product)
        desc = (product.description or "").strip()
        if len(desc) > 280:
            desc = desc[:277].rstrip() + "..."
        candidates.append(
            {
                "id": product.id,
                "name": product.name,
                "category": product.category,
                "brand": product.brand.name if product.brand is not None else None,
                "color": product.color,
                "aesthetic_tags": list(product.aesthetic_tags or []),
                "description": desc or None,
                "price": product.price,
                "currency": product.currency,
                "product_url": product.product_url,
                "is_demonstration": is_demo,
                "is_verified": (product.last_verified_at is not None) and (not is_demo),
            }
        )
    return candidates


def build_ai_user_context(
    db: Session,
    user_id: int,
    *,
    occasion: str | None = None,
    wardrobe_limit: int = 30,
    outfit_limit: int = 10,
    feedback_limit: int = 10,
    calendar_days_ahead: int = 14,
    include_calendar: bool = False,
    include_confirmed_body_preferences: bool = False,
    authorized_for_body_analysis: bool = False,
) -> dict[str, Any]:
    """Assemble a bounded, privacy-safe, JSON-serializable AI user context.

    Does not invoke any LLM or external AI provider.
    """
    base_context = get_user_context(
        db,
        user_id,
        wardrobe_limit=wardrobe_limit,
        outfit_limit=outfit_limit,
        feedback_limit=feedback_limit,
        include_confirmed_body_preferences=include_confirmed_body_preferences,
        authorized_for_body_analysis=authorized_for_body_analysis,
    )

    base_context["recent_feedback"] = get_feedback_for_ai(
        db,
        user_id,
        occasion=occasion,
        limit=feedback_limit,
    )

    if occasion is not None and occasion.strip():
        base_context["request_context"] = {"occasion": occasion.strip()}

    if include_calendar:
        today = date.today()
        end = today + timedelta(days=max(0, calendar_days_ahead))
        events = list_events_in_range(db, user_id, today, end, limit=10, offset=0)
        base_context["upcoming_calendar"] = [
            {
                "id": ev.id,
                "title": ev.title,
                "event_date": ev.event_date.isoformat(),
                "occasion": ev.occasion,
                "outfit_id": ev.outfit_id,
            }
            for ev in events
        ]

    return base_context
