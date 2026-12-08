"""Business logic for the authenticated user's shopping list."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

from fastapi import status
from sqlalchemy.orm import Session

from app.ai.services.context_builder import (
    build_ai_user_context,
    get_shopping_candidates_for_ai,
    get_wardrobe_for_ai,
)
from app.modules.shopping.merchant_providers import (
    MerchantSearchLink,
    build_merchant_links_for_keywords,
    list_supported_merchant_providers,
)
from app.modules.shopping.models import Product, WishlistItem
from app.modules.shopping.repository import (
    add_to_wishlist,
    delete_wishlist_item,
    list_products,
    list_wishlist_items,
    require_wishlist_item,
    update_wishlist_item,
)
from app.modules.shopping.shopping_validation import (
    ShoppingDiscoveryRequest,
    ShoppingItemCreateRequest,
    ShoppingItemStatus,
    ShoppingItemUpdateRequest,
    ShoppingRecommendationRequest,
)
from app.services.ai_client_service import (
    AIProviderError,
    AIProviderTimeoutError,
    AIServiceClientProtocol,
    get_ai_service_client,
)
from app.services.database_service import transaction_scope
from app.utils.api_error import APIError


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


_SHOPPING_CATEGORIES = (
    "top",
    "bottom",
    "outerwear",
    "footwear",
    "ethnic",
    "activewear",
    "accessory",
)

_CATEGORY_SYNONYMS: dict[str, set[str]] = {
    "top": {"top", "tops", "shirt", "t-shirt", "tee", "blouse", "polo", "sweater"},
    "bottom": {"bottom", "bottoms", "pants", "trousers", "jeans", "chinos", "skirt", "shorts"},
    "outerwear": {"outerwear", "jacket", "coat", "blazer", "shacket", "cardigan"},
    "footwear": {"footwear", "shoes", "sneaker", "sneakers", "loafer", "loafers", "boots"},
    "ethnic": {"ethnic", "kurta", "dupatta", "saree", "tunic"},
    "activewear": {"activewear", "athleisure", "joggers", "track", "sweatshirt", "pullover"},
    "accessory": {"accessory", "accessories", "belt", "scarf", "bag", "tote", "cap"},
}


@dataclass(frozen=True, slots=True)
class RankedShoppingRecommendation:
    product: Product
    rationale: str
    match_reasons: list[str]
    compatibility_score: float


@dataclass(frozen=True, slots=True)
class ShoppingRecommendationResult:
    recommendations: list[RankedShoppingRecommendation]
    generation_mode: Literal["ai", "rule_based", "rule_based_fallback"]
    model: str | None = None
    fallback_reason: str | None = None
    sources: list[dict[str, Any]] = field(default_factory=list)
    wardrobe_gaps: list[str] = field(default_factory=list)
    message: str = ""


def _compute_wardrobe_gaps(wardrobe_items: list[dict[str, Any]]) -> list[str]:
    present_buckets: set[str] = set()
    for item in wardrobe_items:
        cat = str(item.get("category") or "").strip().lower()
        sub = str(item.get("subcategory") or "").strip().lower()
        for canonical, aliases in _CATEGORY_SYNONYMS.items():
            if cat in aliases or sub in aliases or canonical in cat:
                present_buckets.add(canonical)
    return [cat for cat in _SHOPPING_CATEGORIES if cat not in present_buckets]


def _extract_comfort_constraints(preferences_dict: dict[str, Any]) -> list[str]:
    constraints: list[str] = []
    fit = preferences_dict.get("preferred_fit")
    if isinstance(fit, str) and fit.strip():
        constraints.append(f"preferred fit: {fit.strip()}")
    comfort_map = preferences_dict.get("comfort_preferences") or {}
    if isinstance(comfort_map, dict):
        for key, value in comfort_map.items():
            if value not in (None, "", False):
                constraints.append(f"{key}: {value}")
    return constraints[:20]


def _rank_candidates_deterministically(
    candidates: list[Product],
    *,
    wardrobe_gaps: list[str],
    style_preferences: list[str],
    preferred_brands: list[str],
    preferred_colors: list[str],
    preferred_fabrics: list[str],
    budget_min: int | None,
    budget_max: int | None,
    budget_currency: str,
    max_recommendations: int,
) -> list[RankedShoppingRecommendation]:
    style_lower = {s.lower() for s in style_preferences}
    brand_lower = {b.lower() for b in preferred_brands}
    color_lower = {c.lower() for c in preferred_colors}
    fabric_lower = {f.lower() for f in preferred_fabrics}
    gap_set = {g.lower() for g in wardrobe_gaps}

    scored: list[tuple[float, int, Product, list[str], str]] = []
    for product in candidates:
        score = 0.35
        reasons: list[str] = []
        cat_lower = (product.category or "").strip().lower()

        if cat_lower in gap_set:
            score += 0.24
            reasons.append(f"Fills {cat_lower} wardrobe gap")

        product_aesthetics = [str(tag) for tag in (product.aesthetic_tags or []) if str(tag).strip()]
        matched_aesthetics = [tag for tag in product_aesthetics if tag.lower() in style_lower]
        if matched_aesthetics:
            score += 0.22
            reasons.append(f"Matches {', '.join(matched_aesthetics[:2])} style")

        product_color = (product.color or "").strip()
        if product_color and any(c in product_color.lower() or product_color.lower() in c for c in color_lower):
            score += 0.14
            reasons.append(f"Matches preferred {product_color} palette")

        brand_name = product.brand.name if product.brand is not None else ""
        if brand_name and brand_name.lower() in brand_lower:
            score += 0.14
            reasons.append(f"From preferred brand {brand_name}")

        text_blob = f"{product.name} {product.description or ''}".lower()
        matched_fabrics = [f for f in fabric_lower if f in text_blob]
        if matched_fabrics:
            score += 0.08
            reasons.append(f"Features {', '.join(matched_fabrics[:2])}")

        if product.price is not None and (budget_min is not None or budget_max is not None):
            if product.currency == budget_currency:
                within_min = budget_min is None or product.price >= budget_min
                within_max = budget_max is None or product.price <= budget_max
                if within_min and within_max:
                    score += 0.10
                    reasons.append(f"Within {budget_currency} budget")
                elif budget_max is not None and product.price > budget_max:
                    score -= 0.08

        if not reasons:
            reasons.append(f"Versatile {cat_lower} staple")

        bounded_score = round(min(max(score, 0.1), 0.99), 2)
        rationale_parts = [f"{product.name}"]
        if brand_name:
            rationale_parts[0] = f"{product.name} by {brand_name}"
        if reasons:
            rationale_parts.append(f"({', '.join(reasons[:3])}).")
        else:
            rationale_parts.append("complements your active wardrobe rotation.")
        scored.append((-bounded_score, product.id, product, reasons[:4], " ".join(rationale_parts)))

    scored.sort(key=lambda entry: (entry[0], entry[1]))
    results: list[RankedShoppingRecommendation] = []
    for neg_score, _, product, reasons, rationale in scored[:max_recommendations]:
        results.append(
            RankedShoppingRecommendation(
                product=product,
                rationale=rationale[:700],
                match_reasons=reasons,
                compatibility_score=round(-neg_score, 2),
            )
        )
    return results


def recommend_shopping_for_user(
    db: Session,
    user_id: int,
    payload: ShoppingRecommendationRequest,
    *,
    ai_client: AIServiceClientProtocol | None = None,
) -> ShoppingRecommendationResult:
    """Generate personalized shopping recommendations anchored strictly to active verified products."""
    context = build_ai_user_context(db, user_id, occasion=payload.occasion, wardrobe_limit=40)
    wardrobe_items = get_wardrobe_for_ai(db, user_id, limit=50)
    wardrobe_gaps = _compute_wardrobe_gaps(wardrobe_items)

    # Fetch active, non-demo, feed-verified products only.
    products = list_products(
        db,
        category=payload.category,
        active_only=True,
        exclude_demo=True,
        verified_only=True,
        limit=50,
        offset=0,
    )
    if not products:
        return ShoppingRecommendationResult(
            recommendations=[],
            generation_mode="rule_based",
            wardrobe_gaps=wardrobe_gaps,
            message="No curated catalog products are currently available for personalized matching.",
        )

    product_by_id = {p.id: p for p in products}
    preferences_dict = context.get("preferences") or {}
    style_preferences = [
        str(a.get("name"))
        for a in (context.get("selected_aesthetics") or [])
        if isinstance(a, dict) and a.get("name")
    ]
    preferred_brands = [
        str(b.get("name"))
        for b in (context.get("preferred_brands") or [])
        if isinstance(b, dict) and b.get("name")
    ]
    preferred_colors = [str(c) for c in (context.get("preferred_colors") or []) if c]
    preferred_fabrics = [str(f) for f in (preferences_dict.get("preferred_fabrics") or []) if f]
    comfort_constraints = _extract_comfort_constraints(preferences_dict)
    budget_min = preferences_dict.get("budget_min")
    budget_max = preferences_dict.get("budget_max")
    budget_currency = str(preferences_dict.get("currency") or "INR").upper()

    candidate_dicts = get_shopping_candidates_for_ai(
        db,
        user_id,
        category=payload.category,
        include_demo=False,
        verified_only=True,
        respect_budget=False,
        limit=50,
    )
    ai_candidates: list[dict[str, Any]] = []
    supplied_candidate_by_id: dict[int, Product] = {}
    for item in candidate_dicts:
        prod = product_by_id.get(item["id"])
        if prod is None:
            continue
        supplied_candidate_by_id[prod.id] = prod
        ai_candidates.append(
            {
                "product_id": item["id"],
                "name": item["name"],
                "brand_name": item.get("brand"),
                "category": item["category"],
                "color": item.get("color"),
                "aesthetic_tags": list(item.get("aesthetic_tags") or []),
                "price": item.get("price"),
                "currency": item.get("currency") or "INR",
                "description": item.get("description"),
            }
        )

    ai_wardrobe = [
        {
            "item_id": item["id"],
            "name": item["name"],
            "category": item["category"],
            "color": item.get("color"),
            "fabric": item.get("fabric"),
            "tags": list(item.get("tags") or []),
        }
        for item in wardrobe_items
    ]

    client = ai_client or get_ai_service_client()
    fallback_reason: str | None = None

    if not payload.use_ai:
        fallback_reason = "Rule-based matching requested."
        mode: Literal["ai", "rule_based", "rule_based_fallback"] = "rule_based"
    elif not client.is_configured():
        if not payload.allow_fallback:
            raise APIError(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="AI shopping recommendation service is not configured.",
                error_code="ai_service_not_configured",
            )
        fallback_reason = "AI shopping recommendation service is not configured."
        mode = "rule_based_fallback"
    else:
        try:
            ai_result = client.recommend_shopping(
                occasion=payload.occasion,
                wardrobe_items=ai_wardrobe,
                candidate_products=ai_candidates,
                style_preferences=style_preferences,
                preferred_brands=preferred_brands,
                preferred_colors=preferred_colors,
                preferred_fabrics=preferred_fabrics,
                comfort_constraints=comfort_constraints,
                budget_min=budget_min,
                budget_max=budget_max,
                budget_currency=budget_currency,
                verified_context={
                    "wardrobe_gaps": wardrobe_gaps,
                    "wardrobe_categories": (context.get("wardrobe_summary") or {}).get("categories", {}),
                    "style_dna_user_type": (context.get("style_dna") or {}).get("user_type"),
                },
                max_recommendations=payload.max_recommendations,
            )
            validated: list[RankedShoppingRecommendation] = []
            seen_ids: set[int] = set()
            for suggestion in ai_result.recommendations:
                if suggestion.product_id in seen_ids:
                    continue
                product = supplied_candidate_by_id.get(suggestion.product_id)
                if product is None:
                    continue
                seen_ids.add(suggestion.product_id)
                validated.append(
                    RankedShoppingRecommendation(
                        product=product,
                        rationale=suggestion.rationale,
                        match_reasons=list(suggestion.match_reasons),
                        compatibility_score=round(suggestion.compatibility_score, 2),
                    )
                )
            if validated:
                return ShoppingRecommendationResult(
                    recommendations=validated[: payload.max_recommendations],
                    generation_mode="ai",
                    model=ai_result.model,
                    sources=list(ai_result.sources),
                    wardrobe_gaps=wardrobe_gaps,
                    message=f"Curated {len(validated[:payload.max_recommendations])} AI-personalized catalog pick(s).",
                )
            fallback_reason = "AI returned no valid verified candidate products."
            mode = "rule_based_fallback"
        except AIProviderTimeoutError as exc:
            if not payload.allow_fallback:
                raise APIError(
                    status_code=status.HTTP_504_GATEWAY_TIMEOUT,
                    detail="AI shopping recommendation request timed out.",
                    error_code="ai_service_timeout",
                ) from exc
            fallback_reason = "AI shopping service timed out."
            mode = "rule_based_fallback"
        except AIProviderError as exc:
            if not payload.allow_fallback:
                raise APIError(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail="AI shopping recommendation service failed or returned invalid data.",
                    error_code="ai_service_unavailable",
                ) from exc
            fallback_reason = str(exc)
            mode = "rule_based_fallback"

    ranked = _rank_candidates_deterministically(
        products,
        wardrobe_gaps=wardrobe_gaps,
        style_preferences=style_preferences,
        preferred_brands=preferred_brands,
        preferred_colors=preferred_colors,
        preferred_fabrics=preferred_fabrics,
        budget_min=budget_min,
        budget_max=budget_max,
        budget_currency=budget_currency,
        max_recommendations=payload.max_recommendations,
    )
    return ShoppingRecommendationResult(
        recommendations=ranked,
        generation_mode=mode,
        fallback_reason=fallback_reason if mode == "rule_based_fallback" else None,
        wardrobe_gaps=wardrobe_gaps,
        message=f"Matched {len(ranked)} catalog pick(s) from your Style DNA and wardrobe gaps.",
    )


@dataclass(frozen=True, slots=True)
class ShoppingDiscoverySuggestionData:
    suggestion_id: str
    title: str
    category: str
    recommended_colors: list[str]
    aesthetics: list[str]
    occasions: list[str]
    styling_explanation: str
    wardrobe_gap_explanation: str | None
    suggested_budget_min: int | None
    suggested_budget_max: int | None
    suggested_currency: str
    search_keywords: str
    suggestion_label: Literal["AI Style Suggestion", "Rule-Based Style Suggestion"]
    merchant_links: list[MerchantSearchLink]


@dataclass(frozen=True, slots=True)
class ShoppingDiscoveryResult:
    suggestions: list[ShoppingDiscoverySuggestionData]
    generation_mode: Literal["ai", "rule_based", "rule_based_fallback"]
    model: str | None = None
    fallback_reason: str | None = None
    sources: list[dict[str, Any]] = field(default_factory=list)
    wardrobe_gaps: list[str] = field(default_factory=list)
    recommended_categories: list[str] = field(default_factory=list)
    selected_platform: Literal["all", "amazon_india", "myntra", "ajio"] = "all"
    supported_platforms: list[dict[str, Any]] = field(default_factory=list)
    message: str = ""


_FALLBACK_CONCEPT_TEMPLATES: dict[str, tuple[str, str]] = {
    "top": ("Relaxed Breathable Everyday Shirt", "breathable cotton relaxed shirt"),
    "bottom": ("Tailored Everyday Trousers", "tailored regular fit chinos trousers"),
    "outerwear": ("Structured Lightweight Layering Jacket", "lightweight cotton casual jacket"),
    "footwear": ("Versatile Everyday Loafers or Sneakers", "classic minimalist sneakers loafers"),
    "ethnic": ("Handloom Cotton Kurta Staple", "handloom cotton straight kurta"),
    "activewear": ("Soft Stretch Active Pullover & Joggers", "cotton stretch athleisure pullover"),
    "accessory": ("Minimalist Everyday Belt or Scarf", "classic woven belt scarf"),
}


def _build_deterministic_discovery_suggestions(
    payload: ShoppingDiscoveryRequest,
    *,
    wardrobe_gaps: list[str],
    style_preferences: list[str],
    preferred_colors: list[str],
    preferred_fabrics: list[str],
    comfort_constraints: list[str],
    effective_budget_min: int | None,
    effective_budget_max: int | None,
    effective_currency: str,
) -> tuple[list[ShoppingDiscoverySuggestionData], list[str]]:
    requested_cat = payload.category.strip().lower() if payload.category and payload.category.strip() else None
    requested_color = payload.color.strip() if payload.color and payload.color.strip() else None
    requested_aes = payload.aesthetic.strip() if payload.aesthetic and payload.aesthetic.strip() else None
    requested_occ = payload.occasion.strip() if payload.occasion and payload.occasion.strip() else None
    search_phrase = payload.search_description.strip() if payload.search_description and payload.search_description.strip() else None

    target_categories: list[str] = []
    if requested_cat and requested_cat in _FALLBACK_CONCEPT_TEMPLATES:
        target_categories.append(requested_cat)
    for gap_cat in wardrobe_gaps:
        if gap_cat not in target_categories:
            target_categories.append(gap_cat)
    for fallback_cat in _SHOPPING_CATEGORIES:
        if fallback_cat not in target_categories:
            target_categories.append(fallback_cat)

    chosen_categories = target_categories[: payload.max_suggestions]
    colors_pool = [requested_color] if requested_color else list(preferred_colors[:3])
    aes_pool = [requested_aes] if requested_aes else list(style_preferences[:2])
    occasions = [requested_occ] if requested_occ else ["Everyday", "Smart Casual"]
    fabric_hint = preferred_fabrics[0] if preferred_fabrics else ""

    suggestions: list[ShoppingDiscoverySuggestionData] = []
    for idx, cat in enumerate(chosen_categories, start=1):
        base_title, base_kw = _FALLBACK_CONCEPT_TEMPLATES.get(
            cat,
            (f"Versatile {cat.title()} Piece", f"{cat} everyday wear"),
        )
        color_choice = colors_pool[(idx - 1) % len(colors_pool)] if colors_pool else ""
        aes_choice = aes_pool[(idx - 1) % len(aes_pool)] if aes_pool else ""

        title_parts = [p for p in (aes_choice, color_choice, base_title) if p]
        title = " ".join(title_parts)[:150] or base_title

        kw_parts = [
            search_phrase if idx == 1 and search_phrase else "",
            aes_choice,
            color_choice,
            fabric_hint if cat in {"top", "bottom", "ethnic"} else "",
            base_kw,
            requested_occ or "",
        ]
        keywords = " ".join(part for part in kw_parts if part).strip()[:120]

        explanation_bits = [f"Suggested {cat} addition"]
        if color_choice:
            explanation_bits.append(f"in your {color_choice} palette")
        if aes_choice:
            explanation_bits.append(f"aligned with {aes_choice} styling")
        if fabric_hint:
            explanation_bits.append(f"prioritizing {fabric_hint} comfort")
        if comfort_constraints:
            explanation_bits.append(f"({comfort_constraints[0]})")
        styling_explanation = " ".join(explanation_bits) + "."

        gap_explanation = (
            f"Helps fill your missing or light {cat} wardrobe category."
            if cat in wardrobe_gaps
            else f"Balances rotation depth across your {cat} essentials."
        )

        links = build_merchant_links_for_keywords(
            keywords,
            platform=payload.platform,
            budget_min_minor=effective_budget_min,
            budget_max_minor=effective_budget_max,
            currency=effective_currency,
        )
        suggestions.append(
            ShoppingDiscoverySuggestionData(
                suggestion_id=f"rule-{cat}-{idx}",
                title=title,
                category=cat,
                recommended_colors=[color_choice] if color_choice else [],
                aesthetics=[aes_choice] if aes_choice else [],
                occasions=occasions[:2],
                styling_explanation=styling_explanation,
                wardrobe_gap_explanation=gap_explanation,
                suggested_budget_min=effective_budget_min,
                suggested_budget_max=effective_budget_max,
                suggested_currency=effective_currency,
                search_keywords=keywords,
                suggestion_label="Rule-Based Style Suggestion",
                merchant_links=links,
            )
        )

    return suggestions, chosen_categories


def discover_shopping_for_user(
    db: Session,
    user_id: int,
    payload: ShoppingDiscoveryRequest,
    *,
    ai_client: AIServiceClientProtocol | None = None,
) -> ShoppingDiscoveryResult:
    """Generate personalized clothing discovery concepts + deterministic multi-store search links."""
    context = build_ai_user_context(db, user_id, occasion=payload.occasion, wardrobe_limit=40)
    wardrobe_items = get_wardrobe_for_ai(db, user_id, limit=50)
    wardrobe_gaps = _compute_wardrobe_gaps(wardrobe_items)

    preferences_dict = context.get("preferences") or {}
    style_preferences = [
        str(a.get("name"))
        for a in (context.get("selected_aesthetics") or [])
        if isinstance(a, dict) and a.get("name")
    ]
    preferred_brands = [
        str(b.get("name"))
        for b in (context.get("preferred_brands") or [])
        if isinstance(b, dict) and b.get("name")
    ]
    preferred_colors = [str(c) for c in (context.get("preferred_colors") or []) if c]
    preferred_fabrics = [str(f) for f in (preferences_dict.get("preferred_fabrics") or []) if f]
    comfort_constraints = _extract_comfort_constraints(preferences_dict)

    has_explicit_budget = payload.budget_min is not None or payload.budget_max is not None
    effective_budget_min = (
        payload.budget_min if has_explicit_budget else preferences_dict.get("budget_min")
    )
    effective_budget_max = (
        payload.budget_max if has_explicit_budget else preferences_dict.get("budget_max")
    )
    effective_currency = (
        payload.budget_currency
        if has_explicit_budget
        else str(preferences_dict.get("currency") or "INR").upper()
    )

    supported_platforms = list_supported_merchant_providers()
    ai_wardrobe = [
        {
            "item_id": item["id"],
            "name": item["name"],
            "category": item["category"],
            "color": item.get("color"),
            "fabric": item.get("fabric"),
            "tags": list(item.get("tags") or []),
        }
        for item in wardrobe_items
    ]

    client = ai_client or get_ai_service_client()
    fallback_reason: str | None = None

    if not payload.use_ai:
        fallback_reason = "Rule-based discovery requested."
        mode: Literal["ai", "rule_based", "rule_based_fallback"] = "rule_based"
    elif not client.is_configured():
        if not payload.allow_fallback:
            raise APIError(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="AI shopping discovery service is not configured.",
                error_code="ai_service_not_configured",
            )
        fallback_reason = "AI shopping discovery service is not configured."
        mode = "rule_based_fallback"
    else:
        try:
            ai_result = client.discover_shopping(
                category=payload.category,
                occasion=payload.occasion,
                color=payload.color,
                aesthetic=payload.aesthetic,
                search_description=payload.search_description,
                platform=payload.platform,
                wardrobe_items=ai_wardrobe,
                style_preferences=style_preferences,
                preferred_brands=preferred_brands,
                preferred_colors=preferred_colors,
                preferred_fabrics=preferred_fabrics,
                comfort_constraints=comfort_constraints,
                budget_min=effective_budget_min,
                budget_max=effective_budget_max,
                budget_currency=effective_currency,
                verified_context={
                    "wardrobe_gaps": wardrobe_gaps,
                    "wardrobe_categories": (context.get("wardrobe_summary") or {}).get("categories", {}),
                    "style_dna_user_type": (context.get("style_dna") or {}).get("user_type"),
                },
                max_suggestions=payload.max_suggestions,
            )
            ai_cards: list[ShoppingDiscoverySuggestionData] = []
            recommended_categories: list[str] = []
            has_any_budget = effective_budget_min is not None or effective_budget_max is not None
            for idx, item in enumerate(ai_result.suggestions[: payload.max_suggestions], start=1):
                links = build_merchant_links_for_keywords(
                    item.search_keywords,
                    platform=payload.platform,
                    budget_min_minor=effective_budget_min,
                    budget_max_minor=effective_budget_max,
                    currency=effective_currency,
                )
                cat_norm = item.category.strip().lower()
                if cat_norm and cat_norm not in recommended_categories:
                    recommended_categories.append(cat_norm)
                ai_cards.append(
                    ShoppingDiscoverySuggestionData(
                        suggestion_id=f"ai-{cat_norm or 'look'}-{idx}",
                        title=item.title,
                        category=item.category,
                        recommended_colors=list(item.recommended_colors),
                        aesthetics=list(item.aesthetics),
                        occasions=list(item.occasions),
                        styling_explanation=item.styling_explanation,
                        wardrobe_gap_explanation=item.wardrobe_gap_explanation,
                        suggested_budget_min=(
                            item.suggested_budget_min if (has_any_budget and item.suggested_budget_min is not None) else (effective_budget_min if has_any_budget else None)
                        ),
                        suggested_budget_max=(
                            item.suggested_budget_max if (has_any_budget and item.suggested_budget_max is not None) else (effective_budget_max if has_any_budget else None)
                        ),
                        suggested_currency=effective_currency,
                        search_keywords=item.search_keywords,
                        suggestion_label="AI Style Suggestion",
                        merchant_links=links,
                    )
                )
            if ai_cards:
                return ShoppingDiscoveryResult(
                    suggestions=ai_cards,
                    generation_mode="ai",
                    model=ai_result.model,
                    sources=list(ai_result.sources),
                    wardrobe_gaps=wardrobe_gaps,
                    recommended_categories=recommended_categories,
                    selected_platform=payload.platform,
                    supported_platforms=supported_platforms,
                    message=f"Generated {len(ai_cards)} AI style discovery suggestion(s) with store links.",
                )
            fallback_reason = "AI returned no usable style discovery suggestions."
            mode = "rule_based_fallback"
        except AIProviderTimeoutError as exc:
            if not payload.allow_fallback:
                raise APIError(
                    status_code=status.HTTP_504_GATEWAY_TIMEOUT,
                    detail="AI shopping discovery request timed out.",
                    error_code="ai_service_timeout",
                ) from exc
            fallback_reason = "AI shopping discovery timed out."
            mode = "rule_based_fallback"
        except AIProviderError as exc:
            if not payload.allow_fallback:
                raise APIError(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail="AI shopping discovery service is temporarily unavailable.",
                    error_code="ai_service_unavailable",
                ) from exc
            fallback_reason = str(exc)
            mode = "rule_based_fallback"

    fallback_cards, recommended_categories = _build_deterministic_discovery_suggestions(
        payload,
        wardrobe_gaps=wardrobe_gaps,
        style_preferences=style_preferences,
        preferred_colors=preferred_colors,
        preferred_fabrics=preferred_fabrics,
        comfort_constraints=comfort_constraints,
        effective_budget_min=effective_budget_min,
        effective_budget_max=effective_budget_max,
        effective_currency=effective_currency,
    )
    return ShoppingDiscoveryResult(
        suggestions=fallback_cards,
        generation_mode=mode,
        fallback_reason=fallback_reason if mode == "rule_based_fallback" else None,
        wardrobe_gaps=wardrobe_gaps,
        recommended_categories=recommended_categories,
        selected_platform=payload.platform,
        supported_platforms=supported_platforms,
        message=f"Generated {len(fallback_cards)} rule-based multi-store discovery suggestion(s).",
    )
