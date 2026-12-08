"""Controller handlers for user shopping list endpoints."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Literal, cast

from sqlalchemy.orm import Session

from app.modules.shopping.merchant_providers import list_supported_merchant_providers
from app.modules.shopping.models import Product, WishlistItem
from app.modules.shopping.providers.registry import (
    list_merchant_feed_authorizations,
    list_provider_capabilities,
)
from app.modules.shopping.shopping_service import (
    add_user_shopping_item,
    delete_user_shopping_item,
    discover_shopping_for_user,
    get_user_shopping_item,
    list_user_shopping_items,
    recommend_shopping_for_user,
    update_user_shopping_item,
    update_user_shopping_item_status,
)
from app.modules.shopping.shopping_validation import (
    MerchantLinkResponse,
    MerchantProviderMetadataResponse,
    ShoppingDiscoveryCardResponse,
    ShoppingDiscoveryRequest,
    ShoppingDiscoveryResponse,
    ShoppingItemCreateRequest,
    ShoppingItemResponse,
    ShoppingItemStatus,
    ShoppingItemStatusRequest,
    ShoppingItemUpdateRequest,
    ShoppingRecommendationRequest,
    ShoppingRecommendationResponse,
    ShoppingRecommendedItem,
    ShoppingProviderCapabilityResponse,
    ShoppingProvidersResponse,
)
from app.schemas.common import MessageResponse, PaginatedResponse, ProductResponse


def compute_product_attribution(
    product: Product,
    *,
    stale_after_hours: int = 24,
) -> tuple[bool, bool, str]:
    """Compute honest demonstration, verification, and freshness status for a product."""
    source = (product.source or "").strip().lower()
    url = (product.product_url or "").strip().lower()
    is_demo = source == "demo_catalog" or "example.com" in url
    is_verified = (product.last_verified_at is not None) and (not is_demo)
    if is_demo:
        return is_demo, is_verified, "demonstration"
    if not bool(product.is_active):
        return is_demo, is_verified, "unavailable"
    if source == "curated_catalog":
        return is_demo, is_verified, "curated_snapshot"
    if product.last_verified_at is None:
        return is_demo, is_verified, "stale"

    verified_at = product.last_verified_at
    if verified_at.tzinfo is not None:
        verified_naive = verified_at.astimezone(timezone.utc).replace(tzinfo=None)
    else:
        verified_naive = verified_at
    now_naive = datetime.now(timezone.utc).replace(tzinfo=None)
    freshness = "recent" if (now_naive - verified_naive) <= timedelta(hours=stale_after_hours) else "stale"
    return is_demo, is_verified, freshness


def _serialize_shopping_item(item: WishlistItem) -> ShoppingItemResponse:
    product = item.product
    is_demo, is_verified, freshness = compute_product_attribution(product)
    suppressed = (not bool(product.is_active)) and (not is_demo)
    status_value = cast(
        Literal["pending", "purchased"],
        item.status if item.status in ("pending", "purchased") else "pending",
    )
    return ShoppingItemResponse(
        product_id=item.product_id,
        brand_id=product.brand_id,
        brand_name=product.brand.name if product.brand is not None else None,
        external_product_id=product.external_product_id,
        merchant=product.merchant,
        name=product.name,
        category=product.category,
        color=product.color,
        aesthetic_tags=list(product.aesthetic_tags or []),
        description=None if suppressed else product.description,
        price=product.price,
        price_max=product.price_max,
        price_precision=product.price_precision,
        currency=product.currency,
        product_url=product.product_url,
        image_url=None if suppressed else product.image_url,
        availability="unknown" if suppressed else product.availability,
        source=product.source,
        last_verified_at=None if suppressed else product.last_verified_at,
        freshness_status="unavailable" if suppressed else freshness,
        is_demonstration=is_demo,
        is_verified=False if suppressed else is_verified,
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


def serialize_product_response(product: Product) -> ProductResponse:
    """Serialize an ORM ``Product`` with consistent freshness and verification metadata."""
    is_demo, is_verified, freshness = compute_product_attribution(product)
    return ProductResponse(
        id=product.id,
        brand_id=product.brand_id,
        brand_name=product.brand.name if product.brand is not None else None,
        external_product_id=product.external_product_id,
        merchant=product.merchant,
        name=product.name,
        category=product.category,
        color=product.color,
        aesthetic_tags=list(product.aesthetic_tags or []),
        description=product.description,
        price=product.price,
        price_max=product.price_max,
        price_precision=product.price_precision,
        currency=product.currency,
        product_url=product.product_url,
        image_url=product.image_url,
        availability=product.availability,
        source=product.source,
        last_verified_at=product.last_verified_at,
        freshness_status=freshness,
        is_demonstration=is_demo,
        is_verified=is_verified,
    )


def list_shopping_providers_controller() -> ShoppingProvidersResponse:
    """Return read-only catalog provider and Explore Stores capability metadata."""
    capabilities = list_provider_capabilities()
    platforms = list_supported_merchant_providers()
    authorizations = list_merchant_feed_authorizations()
    return ShoppingProvidersResponse(
        catalog_providers=[
            ShoppingProviderCapabilityResponse.model_validate(cap.model_dump())
            for cap in capabilities
        ],
        explore_stores_platforms=[
            MerchantProviderMetadataResponse.model_validate(meta)
            for meta in platforms
        ],
        merchant_feed_authorizations=authorizations,
    )


def recommend_shopping_controller(
    db: Session,
    user_id: int,
    payload: ShoppingRecommendationRequest,
) -> ShoppingRecommendationResponse:
    result = recommend_shopping_for_user(db, user_id, payload)
    return ShoppingRecommendationResponse(
        recommendations=[
            ShoppingRecommendedItem(
                product=serialize_product_response(entry.product),
                rationale=entry.rationale,
                match_reasons=entry.match_reasons,
                compatibility_score=entry.compatibility_score,
            )
            for entry in result.recommendations
        ],
        generation_mode=result.generation_mode,
        model=result.model,
        fallback_reason=result.fallback_reason,
        sources=result.sources,
        wardrobe_gaps=result.wardrobe_gaps,
        message=result.message,
    )


def discover_shopping_controller(
    db: Session,
    user_id: int,
    payload: ShoppingDiscoveryRequest,
) -> ShoppingDiscoveryResponse:
    result = discover_shopping_for_user(db, user_id, payload)
    return ShoppingDiscoveryResponse(
        suggestions=[
            ShoppingDiscoveryCardResponse(
                suggestion_id=item.suggestion_id,
                title=item.title,
                category=item.category,
                recommended_colors=item.recommended_colors,
                aesthetics=item.aesthetics,
                occasions=item.occasions,
                styling_explanation=item.styling_explanation,
                wardrobe_gap_explanation=item.wardrobe_gap_explanation,
                suggested_budget_min=item.suggested_budget_min,
                suggested_budget_max=item.suggested_budget_max,
                suggested_currency=item.suggested_currency,
                search_keywords=item.search_keywords,
                suggestion_label=item.suggestion_label,
                merchant_links=[
                    MerchantLinkResponse(
                        merchant_id=link.merchant_id,
                        display_name=link.display_name,
                        cta_label=link.cta_label,
                        url=link.url,
                        approved_domain=link.approved_domain,
                        budget_applied=link.budget_applied,
                        filter_instruction=link.filter_instruction,
                    )
                    for link in item.merchant_links
                ],
            )
            for item in result.suggestions
        ],
        generation_mode=result.generation_mode,
        model=result.model,
        fallback_reason=result.fallback_reason,
        sources=result.sources,
        wardrobe_gaps=result.wardrobe_gaps,
        recommended_categories=result.recommended_categories,
        selected_platform=result.selected_platform,
        supported_platforms=[
            MerchantProviderMetadataResponse.model_validate(meta)
            for meta in result.supported_platforms
        ],
        message=result.message,
    )
