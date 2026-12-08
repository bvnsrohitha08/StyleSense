"""Stateless shopping recommendation request and response contracts."""

from typing import Annotated, Any, Literal
import re

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.recommendations import WardrobeItemInput

_FORBIDDEN_URL_RE = re.compile(r"https?://|www\.|\.com\b|\.in\b", re.IGNORECASE)


class ShoppingCandidateInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    product_id: int = Field(ge=1)
    name: str = Field(min_length=1, max_length=200)
    brand_name: str | None = Field(default=None, max_length=120)
    category: str = Field(min_length=1, max_length=80)
    color: str | None = Field(default=None, max_length=60)
    aesthetic_tags: list[Annotated[str, Field(max_length=60)]] = Field(default_factory=list, max_length=10)
    price: int | None = Field(default=None, ge=0)
    currency: str = Field(default="INR", min_length=3, max_length=3)
    description: str | None = Field(default=None, max_length=400)


class ShoppingRecommendationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    occasion: str | None = Field(default=None, max_length=100)
    wardrobe_items: list[WardrobeItemInput] = Field(default_factory=list, max_length=100)
    candidate_products: list[ShoppingCandidateInput] = Field(min_length=1, max_length=50)
    style_preferences: list[Annotated[str, Field(max_length=100)]] = Field(default_factory=list, max_length=20)
    preferred_brands: list[Annotated[str, Field(max_length=100)]] = Field(default_factory=list, max_length=20)
    preferred_colors: list[Annotated[str, Field(max_length=60)]] = Field(default_factory=list, max_length=20)
    preferred_fabrics: list[Annotated[str, Field(max_length=60)]] = Field(default_factory=list, max_length=20)
    comfort_constraints: list[Annotated[str, Field(max_length=160)]] = Field(default_factory=list, max_length=20)
    budget_min: int | None = Field(default=None, ge=0)
    budget_max: int | None = Field(default=None, ge=0)
    budget_currency: str = Field(default="INR", min_length=3, max_length=3)
    verified_context: dict[str, Any] = Field(default_factory=dict)
    max_recommendations: int = Field(default=6, ge=1, le=6)

    @field_validator("verified_context")
    @classmethod
    def _bound_context(cls, value: dict[str, Any]) -> dict[str, Any]:
        if len(str(value)) > 8000:
            raise ValueError("verified_context exceeds the 8000-character limit")
        return value

    @model_validator(mode="after")
    def _validate_uniqueness_and_bounds(self) -> "ShoppingRecommendationRequest":
        product_ids = [item.product_id for item in self.candidate_products]
        if len(product_ids) != len(set(product_ids)):
            raise ValueError("candidate_products must not contain duplicate product_id values")
        wardrobe_ids = [item.item_id for item in self.wardrobe_items]
        if len(wardrobe_ids) != len(set(wardrobe_ids)):
            raise ValueError("wardrobe_items must not contain duplicate item_id values")
        if len(str(self.model_dump())) > 35000:
            raise ValueError("shopping recommendation context exceeds the 35000-character limit")
        return self


class ShoppingSuggestionItem(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    product_id: int = Field(ge=1)
    rationale: str = Field(min_length=1, max_length=700)
    match_reasons: list[Annotated[str, Field(max_length=120)]] = Field(default_factory=list, max_length=6)
    compatibility_score: float = Field(ge=0.0, le=1.0)


class ShoppingRecommendationResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    recommendations: list[ShoppingSuggestionItem] = Field(max_length=6)
    model: str
    sources: list[dict[str, Any]] = Field(default_factory=list)


class ShoppingDiscoveryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    category: str | None = Field(default=None, max_length=80)
    occasion: str | None = Field(default=None, max_length=100)
    color: str | None = Field(default=None, max_length=60)
    aesthetic: str | None = Field(default=None, max_length=100)
    search_description: str | None = Field(default=None, max_length=250)
    platform: Literal["all", "amazon_india", "myntra", "ajio"] = "all"
    wardrobe_items: list[WardrobeItemInput] = Field(default_factory=list, max_length=100)
    style_preferences: list[Annotated[str, Field(max_length=100)]] = Field(default_factory=list, max_length=20)
    preferred_brands: list[Annotated[str, Field(max_length=100)]] = Field(default_factory=list, max_length=20)
    preferred_colors: list[Annotated[str, Field(max_length=60)]] = Field(default_factory=list, max_length=20)
    preferred_fabrics: list[Annotated[str, Field(max_length=60)]] = Field(default_factory=list, max_length=20)
    comfort_constraints: list[Annotated[str, Field(max_length=160)]] = Field(default_factory=list, max_length=20)
    budget_min: int | None = Field(default=None, ge=0)
    budget_max: int | None = Field(default=None, ge=0)
    budget_currency: str = Field(default="INR", min_length=3, max_length=3)
    verified_context: dict[str, Any] = Field(default_factory=dict)
    max_suggestions: int = Field(default=5, ge=4, le=6)

    @field_validator("verified_context")
    @classmethod
    def _bound_discovery_context(cls, value: dict[str, Any]) -> dict[str, Any]:
        if len(str(value)) > 8000:
            raise ValueError("verified_context exceeds the 8000-character limit")
        return value

    @model_validator(mode="after")
    def _validate_discovery_bounds(self) -> "ShoppingDiscoveryRequest":
        wardrobe_ids = [item.item_id for item in self.wardrobe_items]
        if len(wardrobe_ids) != len(set(wardrobe_ids)):
            raise ValueError("wardrobe_items must not contain duplicate item_id values")
        if len(str(self.model_dump())) > 35000:
            raise ValueError("shopping discovery context exceeds the 35000-character limit")
        return self


class ShoppingDiscoverySuggestionItem(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: str = Field(min_length=2, max_length=160)
    category: str = Field(min_length=1, max_length=80)
    recommended_colors: list[Annotated[str, Field(max_length=50)]] = Field(default_factory=list, max_length=5)
    aesthetics: list[Annotated[str, Field(max_length=60)]] = Field(default_factory=list, max_length=4)
    occasions: list[Annotated[str, Field(max_length=60)]] = Field(default_factory=list, max_length=4)
    styling_explanation: str = Field(min_length=5, max_length=600)
    wardrobe_gap_explanation: str | None = Field(default=None, max_length=350)
    suggested_budget_min: int | None = Field(default=None, ge=0)
    suggested_budget_max: int | None = Field(default=None, ge=0)
    suggested_currency: str = Field(default="INR", min_length=3, max_length=3)
    search_keywords: str = Field(min_length=2, max_length=120)

    @field_validator("title", "styling_explanation", "search_keywords")
    @classmethod
    def _reject_urls_or_domains(cls, value: str) -> str:
        if _FORBIDDEN_URL_RE.search(value):
            raise ValueError("AI suggestions must not contain external URLs or domain names")
        return value


class ShoppingDiscoveryResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    suggestions: list[ShoppingDiscoverySuggestionItem] = Field(min_length=1, max_length=6)
    model: str
    sources: list[dict[str, Any]] = Field(default_factory=list)


ShoppingPlanCategory = Literal[
    "top",
    "bottom",
    "outerwear",
    "footwear",
    "ethnic",
    "activewear",
    "accessory",
]
ShoppingPlanMode = Literal[
    "comprehensive",
    "gap_analysis",
    "shop_the_outfit",
    "budget_plan",
    "capsule",
]


class ShoppingPlanRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    mode: ShoppingPlanMode = "comprehensive"
    occasion: str | None = Field(default=None, max_length=100)
    wardrobe_items: list[WardrobeItemInput] = Field(default_factory=list, max_length=100)
    anchor_items: list[WardrobeItemInput] = Field(default_factory=list, max_length=12)
    style_preferences: list[Annotated[str, Field(max_length=100)]] = Field(default_factory=list, max_length=20)
    preferred_brands: list[Annotated[str, Field(max_length=100)]] = Field(default_factory=list, max_length=20)
    preferred_colors: list[Annotated[str, Field(max_length=60)]] = Field(default_factory=list, max_length=20)
    preferred_fabrics: list[Annotated[str, Field(max_length=60)]] = Field(default_factory=list, max_length=20)
    comfort_constraints: list[Annotated[str, Field(max_length=160)]] = Field(default_factory=list, max_length=20)
    budget_total: int | None = Field(default=None, ge=0)
    budget_currency: str = Field(default="INR", min_length=3, max_length=3)
    verified_context: dict[str, Any] = Field(default_factory=dict)
    max_concepts: int = Field(default=6, ge=2, le=8)

    @field_validator("verified_context")
    @classmethod
    def _bound_plan_context(cls, value: dict[str, Any]) -> dict[str, Any]:
        if len(str(value)) > 10000:
            raise ValueError("verified_context exceeds the 10000-character limit")
        return value

    @model_validator(mode="after")
    def _validate_plan_bounds(self) -> "ShoppingPlanRequest":
        wardrobe_ids = [item.item_id for item in self.wardrobe_items]
        if len(wardrobe_ids) != len(set(wardrobe_ids)):
            raise ValueError("wardrobe_items must not contain duplicate item_id values")
        anchor_ids = [item.item_id for item in self.anchor_items]
        if len(anchor_ids) != len(set(anchor_ids)):
            raise ValueError("anchor_items must not contain duplicate item_id values")
        if len(str(self.model_dump())) > 36000:
            raise ValueError("shopping plan context exceeds the 36000-character limit")
        return self


class ShoppingPlanConceptItem(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: str = Field(min_length=2, max_length=160)
    category: ShoppingPlanCategory
    suggested_colors: list[Annotated[str, Field(max_length=50)]] = Field(default_factory=list, max_length=4)
    priority: Literal["high", "medium", "low"] = "medium"
    occasions: list[Annotated[str, Field(max_length=60)]] = Field(default_factory=list, max_length=4)
    styling_rationale: str = Field(min_length=5, max_length=600)
    versatility_note: str | None = Field(default=None, max_length=350)
    compatible_item_ids: list[int] = Field(default_factory=list, max_length=20)
    search_keywords: str = Field(min_length=2, max_length=120)

    @field_validator("title", "styling_rationale", "versatility_note", "search_keywords")
    @classmethod
    def _reject_plan_urls_or_domains(cls, value: str | None) -> str | None:
        if value is not None and _FORBIDDEN_URL_RE.search(value):
            raise ValueError("AI concepts must not contain external URLs or domain names")
        return value


class ShoppingPlanResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    summary: str = Field(min_length=5, max_length=500)
    concepts: list[ShoppingPlanConceptItem] = Field(min_length=1, max_length=8)
    model: str
    sources: list[dict[str, Any]] = Field(default_factory=list)

    @field_validator("summary")
    @classmethod
    def _reject_summary_urls(cls, value: str) -> str:
        if _FORBIDDEN_URL_RE.search(value):
            raise ValueError("AI summary must not contain external URLs or domain names")
        return value
