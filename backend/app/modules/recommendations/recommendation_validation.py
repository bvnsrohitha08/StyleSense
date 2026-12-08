"""Pydantic v2 validation and response schemas for outfit recommendations and feedback."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from app.schemas.common import ClothingItemResponse, ORMResponseSchema, StrictInputSchema

FeedbackType = Literal["like", "dislike", "save", "not_interested"]


class RecommendationGenerateRequest(StrictInputSchema):
    """Validated parameters for generating personalized outfit recommendations."""

    occasion: str | None = Field(default=None, max_length=100)
    season: str | None = Field(default=None, max_length=50)
    count: int = Field(default=3, ge=1, le=5)
    prefer_ai: bool = True
    allow_fallback: bool = True

    @field_validator("occasion", "season")
    @classmethod
    def _empty_to_none(cls, value: str | None) -> str | None:
        if value is None:
            return None
        clean = value.strip()
        return clean or None


class RecommendationUpdateRequest(StrictInputSchema):
    """Validated payload for updating an owned outfit recommendation."""

    name: str | None = Field(default=None, min_length=1, max_length=150)
    occasion: str | None = Field(default=None, max_length=100)
    is_saved: bool | None = None

    @model_validator(mode="after")
    def _require_at_least_one_field(self) -> "RecommendationUpdateRequest":
        if not self.model_fields_set:
            raise ValueError("At least one field (name, occasion, or is_saved) must be provided.")
        return self


class RecommendationFeedbackRequest(StrictInputSchema):
    """Validated payload for submitting or updating feedback on a recommendation."""

    feedback_type: FeedbackType | None = None
    rating: int | None = Field(default=None, ge=1, le=5)
    comments: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def _validate_feedback_input(self) -> "RecommendationFeedbackRequest":
        if self.feedback_type is None and self.rating is None:
            raise ValueError("Either feedback_type or rating (1-5) must be provided.")
        return self


class OutfitFeedbackResponse(ORMResponseSchema):
    """Serialized recommendation feedback response."""

    id: int
    outfit_id: int
    rating: int
    feedback_type: str
    comments: str | None = None
    created_at: datetime
    updated_at: datetime


class RecommendationResponse(BaseModel):
    """Serialized outfit recommendation with its clothing items and feedback status."""

    id: int
    name: str
    occasion: str | None = None
    season: str | None = None
    description: str | None = None
    explanation: str | None = None
    compatibility_score: float | None = Field(default=None, ge=0.0, le=1.0)
    caveats: list[str] = Field(default_factory=list)
    is_saved: bool
    items: list[ClothingItemResponse]
    feedback: OutfitFeedbackResponse | None = None
    created_at: datetime
    updated_at: datetime


class RecommendationGenerationResponse(BaseModel):
    """Response envelope for recommendation generation requests."""

    items: list[RecommendationResponse]
    count: int
    generation_mode: str = "rule_based"
    model: str | None = None
    sources: list[dict[str, Any]] = Field(default_factory=list)
    fallback_reason: str | None = None
    message: str
