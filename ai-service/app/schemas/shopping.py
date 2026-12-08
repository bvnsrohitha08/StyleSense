"""Stateless shopping recommendation request and response contracts."""

from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.recommendations import WardrobeItemInput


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
