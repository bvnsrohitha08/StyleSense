"""Stateless wardrobe recommendation request and response contracts."""

from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.config import MAX_MESSAGE_CHARS


class WardrobeItemInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    item_id: int = Field(ge=1)
    name: str = Field(min_length=1, max_length=160)
    category: str = Field(min_length=1, max_length=80)
    color: str | None = Field(default=None, max_length=80)
    fabric: str | None = Field(default=None, max_length=80)
    tags: list[Annotated[str, Field(max_length=60)]] = Field(default_factory=list, max_length=20)


class OutfitRecommendationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    message: str = Field(min_length=1, max_length=MAX_MESSAGE_CHARS)
    occasion: str | None = Field(default=None, max_length=100)
    wardrobe_items: list[WardrobeItemInput] = Field(min_length=1, max_length=100)
    style_preferences: list[Annotated[str, Field(max_length=100)]] = Field(default_factory=list, max_length=20)
    preferred_colors: list[Annotated[str, Field(max_length=60)]] = Field(default_factory=list, max_length=20)
    preferred_fabrics: list[Annotated[str, Field(max_length=60)]] = Field(default_factory=list, max_length=20)
    comfort_constraints: list[Annotated[str, Field(max_length=160)]] = Field(default_factory=list, max_length=20)
    verified_context: dict[str, Any] = Field(default_factory=dict)
    max_outfits: int = Field(default=3, ge=1, le=3)

    @field_validator("message")
    @classmethod
    def _nonblank_message(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("message cannot be blank")
        return value.strip()

    @field_validator("verified_context")
    @classmethod
    def _bound_context(cls, value: dict[str, Any]) -> dict[str, Any]:
        if len(str(value)) > 8000:
            raise ValueError("verified_context exceeds the 8000-character limit")
        return value

    @model_validator(mode="after")
    def _unique_item_ids(self) -> "OutfitRecommendationRequest":
        ids = [item.item_id for item in self.wardrobe_items]
        if len(ids) != len(set(ids)):
            raise ValueError("wardrobe_items must not contain duplicate item_id values")
        if len(str(self.model_dump())) > 30000:
            raise ValueError("recommendation context exceeds the 30000-character limit")
        return self


class OutfitSuggestion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item_ids: list[int] = Field(min_length=1, max_length=8)
    rationale: str = Field(min_length=1, max_length=700)
    compatibility_score: float = Field(ge=0.0, le=1.0)
    caveats: list[str] = Field(default_factory=list, max_length=5)


class OutfitRecommendationResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    outfits: list[OutfitSuggestion] = Field(max_length=3)
    model: str
    sources: list[dict[str, Any]] = Field(default_factory=list)
