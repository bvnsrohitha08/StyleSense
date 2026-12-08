"""Shared Pydantic v2 request/response schemas with strict validation."""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any, Generic, Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

T = TypeVar("T")


def _serialize_utc(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    else:
        dt = dt.astimezone(timezone.utc)
    return dt.isoformat().replace("+00:00", "Z")


class StrictInputSchema(BaseModel):
    """Base schema for request payloads that forbids unexpected or ownership fields."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class ORMResponseSchema(BaseModel):
    """Base schema for ORM-backed API responses."""

    model_config = ConfigDict(from_attributes=True)


class ErrorResponse(BaseModel):
    """Structured public API error payload."""

    detail: str
    error_code: str


class MessageResponse(BaseModel):
    """Simple confirmation message response."""

    message: str


class PaginationParams(StrictInputSchema):
    """Validated pagination parameters."""

    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)


class PaginatedResponse(BaseModel, Generic[T]):
    """Consistent paginated collection envelope."""

    items: list[T]
    limit: int
    offset: int
    count: int


# --- Public catalog schemas ---


class AestheticResponse(ORMResponseSchema):
    """Safe public representation of a fashion aesthetic."""

    id: int
    name: str
    description: str | None = None
    image_url: str | None = None


class BrandResponse(ORMResponseSchema):
    """Safe public representation of a fashion brand."""

    id: int
    name: str
    website: str | None = None
    logo_url: str | None = None


class ProductResponse(ORMResponseSchema):
    """Safe public representation of a catalog product.

    Explicitly marks demonstration items so they are never confused with
    verified real-world shopping listings.
    """

    id: int
    brand_id: int | None = None
    brand_name: str | None = None
    external_product_id: str | None = None
    merchant: str | None = None
    name: str
    category: str
    color: str | None = None
    aesthetic_tags: list[str] = Field(default_factory=list)
    description: str | None = None
    price: int | None = Field(default=None, ge=0, description="Minor currency units (e.g., paise)")
    price_max: int | None = Field(default=None, ge=0, description="Upper variant price bound in minor units when applicable")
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


# --- Authenticated user & profile schemas ---


class UserProfileResponse(ORMResponseSchema):
    """Public-safe authenticated user profile (never exposes password_hash)."""

    id: int
    name: str
    email: str
    is_active: bool
    created_at: datetime
    updated_at: datetime


class StyleDNAResponse(ORMResponseSchema):
    """User Style DNA profile response."""

    id: int
    user_type: str | None = None
    preferred_colors: list[str]
    style_description: str | None = None
    updated_at: datetime


class PreferenceResponse(ORMResponseSchema):
    """User clothing and budget preferences response."""

    id: int
    preferred_fabrics: list[str]
    preferred_fit: str | None = None
    comfort_preferences: dict[str, Any]
    budget_min: int | None = None
    budget_max: int | None = None
    currency: str
    updated_at: datetime


class PreferenceUpdate(StrictInputSchema):
    """Validated preference update payload."""

    preferred_fabrics: list[str] | None = None
    preferred_fit: str | None = Field(default=None, max_length=100)
    comfort_preferences: dict[str, Any] | None = None
    budget_min: int | None = Field(default=None, ge=0)
    budget_max: int | None = Field(default=None, ge=0)
    currency: str = Field(default="INR", min_length=3, max_length=3)

    @field_validator("currency")
    @classmethod
    def _normalize_currency(cls, value: str) -> str:
        clean = value.strip().upper()
        if len(clean) != 3 or not clean.isalpha():
            raise ValueError("Currency must be a 3-letter ISO code.")
        return clean

    @model_validator(mode="after")
    def _validate_budget_range(self) -> "PreferenceUpdate":
        if (
            self.budget_min is not None
            and self.budget_max is not None
            and self.budget_max < self.budget_min
        ):
            raise ValueError("budget_max must be greater than or equal to budget_min.")
        return self


# --- Digital closet schemas ---


class ClothingItemCreate(StrictInputSchema):
    """Request payload for adding a garment to the authenticated user's closet."""

    name: str = Field(min_length=1, max_length=150)
    category: str = Field(min_length=1, max_length=100)
    subcategory: str | None = Field(default=None, max_length=100)
    color: str | None = Field(default=None, max_length=100)
    fabric: str | None = Field(default=None, max_length=100)
    brand_id: int | None = Field(default=None, ge=1)
    size: str | None = Field(default=None, max_length=50)
    image_url: str | None = Field(default=None, max_length=2000)
    ai_description: str | None = Field(default=None, max_length=4000)
    tags: list[str] = Field(default_factory=list)


class ClothingItemUpdate(StrictInputSchema):
    """Request payload for updating an owned garment (forbids user_id/id changes)."""

    name: str | None = Field(default=None, min_length=1, max_length=150)
    category: str | None = Field(default=None, min_length=1, max_length=100)
    subcategory: str | None = Field(default=None, max_length=100)
    color: str | None = Field(default=None, max_length=100)
    fabric: str | None = Field(default=None, max_length=100)
    brand_id: int | None = Field(default=None, ge=1)
    size: str | None = Field(default=None, max_length=50)
    image_url: str | None = Field(default=None, max_length=2000)
    ai_description: str | None = Field(default=None, max_length=4000)
    tags: list[str] | None = None


class ClothingItemResponse(ORMResponseSchema):
    """Safe response representation of a user's wardrobe item."""

    id: int
    name: str
    category: str
    subcategory: str | None = None
    color: str | None = None
    fabric: str | None = None
    brand_id: int | None = None
    size: str | None = None
    image_url: str | None = None
    ai_description: str | None = None
    tags: list[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime


# --- Reusable module validation contracts for upcoming Phase 4/5 routes ---


class OutfitFeedbackCreate(StrictInputSchema):
    """Validated outfit feedback payload."""

    rating: int = Field(ge=1, le=5)
    comments: str | None = Field(default=None, max_length=2000)


class MessageCreate(StrictInputSchema):
    """Validated assistant message payload."""

    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=8000)
    image_url: str | None = Field(default=None, max_length=2000)


class CalendarEventCreate(StrictInputSchema):
    """Validated calendar scheduling payload."""

    outfit_id: int = Field(ge=1)
    title: str = Field(min_length=1, max_length=150)
    event_date: date
    occasion: str | None = Field(default=None, max_length=100)
    notes: str | None = Field(default=None, max_length=2000)
