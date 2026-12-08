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
    name: str
    category: str
    color: str | None = None
    aesthetic_tags: list[str] = Field(default_factory=list)
    description: str | None = None
    price: int | None = None
    currency: str
    product_url: str
    image_url: str | None = None
    source: str | None = None
    last_verified_at: datetime | None = None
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
