"""Pydantic v2 validation schemas specific to digital wardrobe media updates."""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator, model_validator

from app.db.exceptions import InvalidDataError
from app.schemas.common import StrictInputSchema
from app.services.image_storage_service import MAX_IMAGE_REFERENCE_CHARS, validate_image_url


class ClothingItemMediaUpdate(StrictInputSchema):
    """Validated payload for updating clothing item image reference or AI notes."""

    image_url: str | None = Field(default=None, max_length=2000)
    ai_description: str | None = Field(default=None, max_length=4000)

    @field_validator("image_url")
    @classmethod
    def _validate_url(cls, value: str | None) -> str | None:
        try:
            return validate_image_url(value)
        except InvalidDataError as exc:
            raise ValueError(str(exc)) from exc

    @model_validator(mode="after")
    def _require_at_least_one_field(self) -> "ClothingItemMediaUpdate":
        if not self.model_fields_set:
            raise ValueError("At least one media field (image_url or ai_description) is required.")
        return self


class ClosetItemVisionAnalyzeRequest(StrictInputSchema):
    """Validated payload for analyzing an owned garment image via standalone vision service."""

    prompt: str = Field(
        default="Describe the garment category, colors, fabric texture, and styling details concisely.",
        min_length=1,
        max_length=2000,
    )
    image_url: str | None = Field(default=None, max_length=MAX_IMAGE_REFERENCE_CHARS)
    save_description: bool = False


class ClosetVisionClothingItem(BaseModel):
    """Structured visible clothing item returned from AI vision analysis."""

    category: str
    visible_color: str = ""
    pattern: str = ""
    visible_details: str = ""


class ClosetItemVisionAnalyzeResponse(BaseModel):
    """Result of AI vision analysis for an owned wardrobe item."""

    item_id: int
    description: str
    items: list[ClosetVisionClothingItem] = Field(default_factory=list)
    uncertainties: list[str] = Field(default_factory=list)
    model: str
    saved_to_item: bool
