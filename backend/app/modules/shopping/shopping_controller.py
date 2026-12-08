"""Controller handlers for user shopping list endpoints."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Literal, cast

from sqlalchemy.orm import Session

from app.modules.closet.models import ClothingItem
from app.modules.shopping.merchant_providers import (
    build_merchant_links_for_keywords,
    list_supported_merchant_providers,
)
from app.modules.shopping.models import Product, SavedShoppingConcept, WishlistItem
from app.modules.shopping.planning_service import plan_shopping_for_user
from app.modules.shopping.providers.registry import (
    list_merchant_feed_authorizations,
    list_provider_capabilities,
)
from app.modules.shopping.repository import (
    delete_saved_shopping_concept,
    list_saved_shopping_concepts,
    save_shopping_concept,
    update_saved_shopping_concept,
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
    ShoppingPlanConceptResponse,
    ShoppingPlanRequest,
    ShoppingPlanResponse,
    ShoppingProviderCapabilityResponse,
    ShoppingProvidersResponse,
    ShoppingRecommendationRequest,
    ShoppingRecommendationResponse,
    ShoppingRecommendedItem,
    BudgetPlanSummaryResponse,
    CompatibleGarmentPreview,
    SavedShoppingConceptCreateRequest,
    SavedShoppingConceptResponse,
    SavedShoppingConceptUpdateRequest,
    WardrobeGapItemResponse,
    WardrobeStatsResponse,
)
from app.services.database_service import transaction_scope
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


def _serialize_garment_preview(item: ClothingItem) -> CompatibleGarmentPreview:
    return CompatibleGarmentPreview(
        id=item.id,
        name=item.name,
        category=item.category,
        color=item.color,
        image_url=item.image_url,
    )


def _serialize_merchant_links(links: list[Any]) -> list[MerchantLinkResponse]:
    return [
        MerchantLinkResponse(
            merchant_id=link.merchant_id,
            display_name=link.display_name,
            cta_label=link.cta_label,
            url=link.url,
            approved_domain=link.approved_domain,
            budget_applied=link.budget_applied,
            filter_instruction=link.filter_instruction,
        )
        for link in links
    ]


def plan_shopping_controller(
    db: Session,
    user_id: int,
    payload: ShoppingPlanRequest,
) -> ShoppingPlanResponse:
    result = plan_shopping_for_user(db, user_id, payload)
    stats = result.wardrobe_stats
    return ShoppingPlanResponse(
        mode=payload.mode,
        summary=result.summary,
        generation_mode=result.generation_mode,
        model=result.model,
        fallback_reason=result.fallback_reason,
        sources=result.sources,
        wardrobe_stats=WardrobeStatsResponse(
            total_active_items=stats.total_active_items,
            category_counts=stats.category_counts,
            top_colors=stats.top_colors,
            seasons_detected=stats.seasons_detected,
            occasions_detected=stats.occasions_detected,
            data_sufficiency=stats.data_sufficiency,
            sufficiency_note=stats.sufficiency_note,
        ),
        identified_gaps=[
            WardrobeGapItemResponse(
                category=g.category,
                owned_count=g.owned_count,
                priority=g.priority,
                reason=g.reason,
            )
            for g in stats.identified_gaps
        ],
        selected_anchor_garments=[
            _serialize_garment_preview(g) for g in result.selected_anchor_garments
        ],
        budget_summary=BudgetPlanSummaryResponse(
            has_budget=result.has_budget,
            total_budget=result.total_budget,
            total_allocated=result.total_allocated,
            remaining_budget=result.remaining_budget,
            currency=result.currency,
            note=result.budget_note,
        ),
        concepts=[
            ShoppingPlanConceptResponse(
                concept_id=c.concept_id,
                title=c.title,
                category=c.category,
                priority=c.priority,
                reason=c.reason,
                versatility_note=c.versatility_note,
                suggested_colors=c.suggested_colors,
                occasions=c.occasions,
                compatible_item_ids=c.compatible_item_ids,
                compatible_garments=[_serialize_garment_preview(g) for g in c.compatible_garments],
                estimated_new_outfits=c.estimated_new_outfits,
                duplicate_warning=c.duplicate_warning,
                allocated_budget=c.allocated_budget,
                suggested_budget_min=c.suggested_budget_min,
                suggested_budget_max=c.suggested_budget_max,
                budget_currency=c.budget_currency,
                search_keywords=c.search_keywords,
                suggestion_label=c.suggestion_label,
                merchant_links=_serialize_merchant_links(c.merchant_links),
            )
            for c in result.concepts
        ],
        supported_platforms=[
            MerchantProviderMetadataResponse.model_validate(meta)
            for meta in result.supported_platforms
        ],
        message=result.message,
    )


def _serialize_saved_concept(record: SavedShoppingConcept) -> SavedShoppingConceptResponse:
    links = build_merchant_links_for_keywords(
        record.search_keywords,
        platform="all",
        budget_min_minor=record.suggested_budget_min,
        budget_max_minor=record.suggested_budget_max,
        currency=record.currency,
    )
    priority_val = cast(
        Literal["high", "medium", "low"],
        record.priority if record.priority in ("high", "medium", "low") else "medium",
    )
    return SavedShoppingConceptResponse(
        id=record.id,
        concept_key=record.concept_key,
        title=record.title,
        category=record.category,
        priority=priority_val,
        suggested_colors=list(record.suggested_colors or []),
        occasions=list(record.occasions or []),
        rationale=record.rationale,
        search_keywords=record.search_keywords,
        suggested_budget_min=record.suggested_budget_min,
        suggested_budget_max=record.suggested_budget_max,
        currency=record.currency,
        compatible_item_ids=list(record.compatible_item_ids or []),
        notes=record.notes,
        merchant_links=_serialize_merchant_links(links),
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


def list_saved_concepts_controller(
    db: Session,
    user_id: int,
    *,
    limit: int = 50,
    offset: int = 0,
) -> PaginatedResponse[SavedShoppingConceptResponse]:
    records = list_saved_shopping_concepts(db, user_id, limit=limit, offset=offset)
    items = [_serialize_saved_concept(rec) for rec in records]
    return PaginatedResponse(items=items, limit=limit, offset=offset, count=len(items))


def save_concept_controller(
    db: Session,
    user_id: int,
    payload: SavedShoppingConceptCreateRequest,
) -> SavedShoppingConceptResponse:
    with transaction_scope(db):
        record = save_shopping_concept(
            db,
            user_id,
            title=payload.title,
            category=payload.category,
            priority=payload.priority,
            suggested_colors=payload.suggested_colors,
            occasions=payload.occasions,
            rationale=payload.rationale,
            search_keywords=payload.search_keywords,
            suggested_budget_min=payload.suggested_budget_min,
            suggested_budget_max=payload.suggested_budget_max,
            currency=payload.currency,
            compatible_item_ids=payload.compatible_item_ids,
            notes=payload.notes,
        )
    return _serialize_saved_concept(record)


def update_saved_concept_controller(
    db: Session,
    user_id: int,
    concept_id: int,
    payload: SavedShoppingConceptUpdateRequest,
) -> SavedShoppingConceptResponse:
    updates = payload.model_dump(exclude_unset=True)
    clear_notes = "notes" in updates and (
        updates["notes"] is None or not str(updates["notes"]).strip()
    )
    with transaction_scope(db):
        record = update_saved_shopping_concept(
            db,
            user_id,
            concept_id,
            notes=updates.get("notes"),
            clear_notes=clear_notes,
        )
    return _serialize_saved_concept(record)


def delete_saved_concept_controller(
    db: Session,
    user_id: int,
    concept_id: int,
) -> MessageResponse:
    with transaction_scope(db):
        delete_saved_shopping_concept(db, user_id, concept_id)
    return MessageResponse(message="Saved shopping idea removed.")
