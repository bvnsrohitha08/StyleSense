"""Pydantic v2 validation and response schemas for user shopping list items."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator

from app.schemas.common import ProductResponse, StrictInputSchema

ShoppingItemStatus = Literal["pending", "purchased"]


class ShoppingItemCreateRequest(StrictInputSchema):
    """Validated payload for adding a catalog product to the user's shopping list."""

    product_id: int = Field(ge=1)
    notes: str | None = Field(default=None, max_length=2000)
    status: ShoppingItemStatus = "pending"


class ShoppingItemUpdateRequest(StrictInputSchema):
    """Validated payload for updating details or status on a user's shopping item."""

    notes: str | None = Field(default=None, max_length=2000)
    status: ShoppingItemStatus | None = None

    @model_validator(mode="after")
    def _validate_updates(self) -> "ShoppingItemUpdateRequest":
        if not self.model_fields_set:
            raise ValueError("At least one field (notes or status) must be provided.")
        if "status" in self.model_fields_set and self.status is None:
            raise ValueError("status cannot be null when provided.")
        return self


class ShoppingItemStatusRequest(StrictInputSchema):
    """Validated payload for toggling a shopping item's purchased/pending status."""

    status: ShoppingItemStatus


class ShoppingItemResponse(BaseModel):
    """Serialized shopping list entry combining catalog product info with user state."""

    product_id: int
    brand_id: int | None = None
    brand_name: str | None = None
    external_product_id: str | None = None
    merchant: str | None = None
    name: str
    category: str
    color: str | None = None
    aesthetic_tags: list[str] = Field(default_factory=list)
    description: str | None = None
    price: int | None = None
    price_max: int | None = None
    price_precision: str | None = None
    currency: str
    product_url: str
    image_url: str | None = None
    availability: str | None = None
    source: str | None = None
    last_verified_at: datetime | None = None
    freshness_status: str | None = None
    is_demonstration: bool = False
    is_verified: bool = False
    notes: str | None = None
    status: ShoppingItemStatus
    created_at: datetime
    updated_at: datetime


class ShoppingRecommendationRequest(StrictInputSchema):
    """Validated payload for requesting personalized shopping recommendations."""

    occasion: str | None = Field(default=None, max_length=100)
    category: str | None = Field(default=None, max_length=80)
    max_recommendations: int = Field(default=6, ge=1, le=6)
    use_ai: bool = True
    allow_fallback: bool = True


class ShoppingRecommendedItem(BaseModel):
    """Grounded personalized product recommendation with styling rationale."""

    product: ProductResponse
    rationale: str
    match_reasons: list[str] = Field(default_factory=list)
    compatibility_score: float = Field(ge=0.0, le=1.0)


class ShoppingRecommendationResponse(BaseModel):
    """Response payload for personalized AI or rule-based shopping recommendations."""

    recommendations: list[ShoppingRecommendedItem]
    generation_mode: Literal["ai", "rule_based", "rule_based_fallback"]
    model: str | None = None
    fallback_reason: str | None = None
    sources: list[dict[str, Any]] = Field(default_factory=list)
    wardrobe_gaps: list[str] = Field(default_factory=list)
    message: str


MerchantPlatformFilter = Literal["all", "amazon_india", "myntra", "ajio"]
MerchantId = Literal["amazon_india", "myntra", "ajio"]


class ShoppingDiscoveryRequest(StrictInputSchema):
    """Validated payload for personalized multi-store shopping discovery."""

    category: str | None = Field(default=None, max_length=80)
    occasion: str | None = Field(default=None, max_length=100)
    color: str | None = Field(default=None, max_length=60)
    aesthetic: str | None = Field(default=None, max_length=100)
    budget_min: int | None = Field(default=None, ge=0, description="Minor currency units (paise)")
    budget_max: int | None = Field(default=None, ge=0, description="Minor currency units (paise)")
    budget_currency: str = Field(default="INR", min_length=3, max_length=3)
    platform: MerchantPlatformFilter = "all"
    search_description: str | None = Field(default=None, max_length=250)
    max_suggestions: int = Field(default=5, ge=4, le=6)
    use_ai: bool = True
    allow_fallback: bool = True

    @model_validator(mode="after")
    def _validate_budget_bounds(self) -> "ShoppingDiscoveryRequest":
        if (
            self.budget_min is not None
            and self.budget_max is not None
            and self.budget_max < self.budget_min
        ):
            raise ValueError("budget_max must be greater than or equal to budget_min.")
        self.budget_currency = self.budget_currency.strip().upper()
        return self


class MerchantLinkResponse(BaseModel):
    """Deterministic external search link bound to an approved Indian merchant domain."""

    merchant_id: MerchantId
    display_name: str
    cta_label: str
    url: str
    approved_domain: str
    budget_applied: bool = False
    filter_instruction: str | None = None


class MerchantProviderMetadataResponse(BaseModel):
    """Public capability metadata for each supported shopping discovery provider."""

    merchant_id: MerchantId
    display_name: str
    approved_domain: str
    supported_params: list[str]
    supports_budget_filter: bool


class ShoppingDiscoveryCardResponse(BaseModel):
    """Personalized clothing concept card paired with verified merchant search links."""

    suggestion_id: str
    title: str
    category: str
    recommended_colors: list[str] = Field(default_factory=list)
    aesthetics: list[str] = Field(default_factory=list)
    occasions: list[str] = Field(default_factory=list)
    styling_explanation: str
    wardrobe_gap_explanation: str | None = None
    suggested_budget_min: int | None = None
    suggested_budget_max: int | None = None
    suggested_currency: str = "INR"
    search_keywords: str
    suggestion_label: Literal["AI Style Suggestion", "Rule-Based Style Suggestion"]
    merchant_links: list[MerchantLinkResponse]


class ShoppingProviderCapabilityResponse(BaseModel):
    """Public capability metadata for a catalog/discovery provider."""

    provider_id: str
    display_name: str
    provider_type: str
    status: str
    is_enabled: bool
    supports_live_sync: bool = False
    supports_direct_product_links: bool = True
    attribution_label: str
    note: str | None = None


class ShoppingProvidersResponse(BaseModel):
    """Read-only list of catalog providers and merchant authorization statuses."""

    catalog_providers: list[ShoppingProviderCapabilityResponse]
    explore_stores_platforms: list[MerchantProviderMetadataResponse]
    merchant_feed_authorizations: list[dict[str, Any]] = Field(default_factory=list)


class ShoppingDiscoveryResponse(BaseModel):
    """Response payload for Multi-Store AI Shopping Discovery."""

    suggestions: list[ShoppingDiscoveryCardResponse]
    generation_mode: Literal["ai", "rule_based", "rule_based_fallback"]
    model: str | None = None
    fallback_reason: str | None = None
    sources: list[dict[str, Any]] = Field(default_factory=list)
    wardrobe_gaps: list[str] = Field(default_factory=list)
    recommended_categories: list[str] = Field(default_factory=list)
    selected_platform: MerchantPlatformFilter = "all"
    supported_platforms: list[MerchantProviderMetadataResponse] = Field(default_factory=list)
    message: str


ShoppingPlanMode = Literal[
    "comprehensive",
    "gap_analysis",
    "shop_the_outfit",
    "budget_plan",
    "capsule",
]
ConceptPriority = Literal["high", "medium", "low"]


class ShoppingPlanRequest(StrictInputSchema):
    """Validated payload for Phase 19.3 intelligent shopping planning."""

    mode: ShoppingPlanMode = "comprehensive"
    selected_clothing_item_ids: list[int] = Field(default_factory=list, max_length=12)
    outfit_id: int | None = Field(default=None, ge=1)
    occasion: str | None = Field(default=None, max_length=100)
    total_budget: int | None = Field(
        default=None,
        ge=0,
        description="Optional INR budget in minor currency units (paise)",
    )
    currency: str = Field(default="INR", min_length=3, max_length=3)
    platform: MerchantPlatformFilter = "all"
    max_concepts: int = Field(default=6, ge=2, le=8)
    use_ai: bool = True
    allow_fallback: bool = True

    @model_validator(mode="after")
    def _validate_plan_inputs(self) -> "ShoppingPlanRequest":
        self.currency = self.currency.strip().upper()
        deduped: list[int] = []
        seen: set[int] = set()
        for cid in self.selected_clothing_item_ids:
            if cid < 1:
                raise ValueError("selected_clothing_item_ids entries must be >= 1.")
            if cid not in seen:
                seen.add(cid)
                deduped.append(cid)
        self.selected_clothing_item_ids = deduped
        return self


class CompatibleGarmentPreview(BaseModel):
    """Safe preview of an owned closet garment used in outfit/capsule compatibility."""

    id: int
    name: str
    category: str
    color: str | None = None
    image_url: str | None = None


class ShoppingPlanConceptResponse(BaseModel):
    """Normalized wardrobe-grounded shopping concept card with budget and store search links."""

    concept_id: str
    title: str
    category: str
    priority: ConceptPriority
    reason: str
    versatility_note: str | None = None
    suggested_colors: list[str] = Field(default_factory=list)
    occasions: list[str] = Field(default_factory=list)
    compatible_item_ids: list[int] = Field(default_factory=list)
    compatible_garments: list[CompatibleGarmentPreview] = Field(default_factory=list)
    estimated_new_outfits: int = 0
    duplicate_warning: str | None = None
    allocated_budget: int | None = None
    suggested_budget_min: int | None = None
    suggested_budget_max: int | None = None
    budget_currency: str = "INR"
    budget_label: str = "Suggested budget — check store for actual price"
    search_keywords: str
    suggestion_label: Literal["AI Wardrobe Concept", "Rule-Based Wardrobe Concept"]
    merchant_links: list[MerchantLinkResponse]


class WardrobeGapItemResponse(BaseModel):
    """Grounded wardrobe gap summary derived strictly from actual owned garments."""

    category: str
    owned_count: int
    priority: ConceptPriority
    reason: str


class WardrobeStatsResponse(BaseModel):
    """Real authenticated wardrobe inventory metrics (never fabricated)."""

    total_active_items: int
    category_counts: dict[str, int] = Field(default_factory=dict)
    top_colors: list[str] = Field(default_factory=list)
    seasons_detected: list[str] = Field(default_factory=list)
    occasions_detected: list[str] = Field(default_factory=list)
    data_sufficiency: Literal["empty", "limited", "moderate", "rich"]
    sufficiency_note: str


class BudgetPlanSummaryResponse(BaseModel):
    """Deterministic minor-unit budget allocation summary."""

    has_budget: bool
    total_budget: int | None = None
    total_allocated: int | None = None
    remaining_budget: int | None = None
    currency: str = "INR"
    note: str


class ShoppingPlanResponse(BaseModel):
    """Consolidated response for Wardrobe Gap, Shop the Outfit, Budget, and Capsule planning."""

    mode: ShoppingPlanMode
    summary: str
    generation_mode: Literal["ai", "rule_based", "rule_based_fallback"]
    model: str | None = None
    fallback_reason: str | None = None
    sources: list[dict[str, Any]] = Field(default_factory=list)
    wardrobe_stats: WardrobeStatsResponse
    identified_gaps: list[WardrobeGapItemResponse] = Field(default_factory=list)
    selected_anchor_garments: list[CompatibleGarmentPreview] = Field(default_factory=list)
    budget_summary: BudgetPlanSummaryResponse
    concepts: list[ShoppingPlanConceptResponse] = Field(default_factory=list)
    supported_platforms: list[MerchantProviderMetadataResponse] = Field(default_factory=list)
    message: str


class SavedShoppingConceptCreateRequest(StrictInputSchema):
    """Validated payload for bookmarking a shopping concept idea."""

    title: str = Field(min_length=2, max_length=200)
    category: str = Field(min_length=1, max_length=80)
    priority: ConceptPriority = "medium"
    suggested_colors: list[str] = Field(default_factory=list, max_length=5)
    occasions: list[str] = Field(default_factory=list, max_length=5)
    rationale: str | None = Field(default=None, max_length=2000)
    search_keywords: str = Field(min_length=2, max_length=160)
    suggested_budget_min: int | None = Field(default=None, ge=0)
    suggested_budget_max: int | None = Field(default=None, ge=0)
    currency: str = Field(default="INR", min_length=3, max_length=3)
    compatible_item_ids: list[int] = Field(default_factory=list, max_length=20)
    notes: str | None = Field(default=None, max_length=1000)

    @model_validator(mode="after")
    def _validate_concept_budget(self) -> "SavedShoppingConceptCreateRequest":
        self.currency = self.currency.strip().upper()
        if (
            self.suggested_budget_min is not None
            and self.suggested_budget_max is not None
            and self.suggested_budget_max < self.suggested_budget_min
        ):
            raise ValueError("suggested_budget_max must be greater than or equal to suggested_budget_min.")
        return self


class SavedShoppingConceptUpdateRequest(StrictInputSchema):
    """Validated payload for updating notes on a saved shopping concept."""

    notes: str | None = Field(default=None, max_length=1000)


class SavedShoppingConceptResponse(BaseModel):
    """Serialized saved shopping idea returned to the owner."""

    id: int
    concept_key: str
    title: str
    category: str
    priority: ConceptPriority
    suggested_colors: list[str] = Field(default_factory=list)
    occasions: list[str] = Field(default_factory=list)
    rationale: str | None = None
    search_keywords: str
    suggested_budget_min: int | None = None
    suggested_budget_max: int | None = None
    currency: str
    compatible_item_ids: list[int] = Field(default_factory=list)
    notes: str | None = None
    merchant_links: list[MerchantLinkResponse] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
