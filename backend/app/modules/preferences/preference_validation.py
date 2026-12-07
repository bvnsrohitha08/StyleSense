"""Pydantic v2 validation schemas for style preferences and preferred brands."""

from __future__ import annotations

from typing import Any

from pydantic import Field, field_validator, model_validator

from app.schemas.common import StrictInputSchema


class PreferencePatchRequest(StrictInputSchema):
    """Validated payload for partially updating user clothing and fashion preferences."""

    preferred_fabrics: list[str] | None = None
    preferred_fit: str | None = Field(default=None, max_length=100)
    comfort_preferences: dict[str, Any] | None = None
    budget_min: int | None = Field(default=None, ge=0)
    budget_max: int | None = Field(default=None, ge=0)
    currency: str | None = Field(default=None, min_length=3, max_length=3)

    @field_validator("currency")
    @classmethod
    def _normalize_currency(cls, value: str | None) -> str | None:
        if value is None:
            return None
        clean = value.strip().upper()
        if len(clean) != 3 or not clean.isalpha():
            raise ValueError("Currency must be a 3-letter ISO code.")
        return clean

    @model_validator(mode="after")
    def _validate_patch(self) -> "PreferencePatchRequest":
        if not self.model_fields_set:
            raise ValueError("At least one preference field must be provided.")
        if (
            self.budget_min is not None
            and self.budget_max is not None
            and self.budget_max < self.budget_min
        ):
            raise ValueError("budget_max must be greater than or equal to budget_min.")
        return self


class UserBrandsUpdateRequest(StrictInputSchema):
    """Validated payload for replacing the authenticated user's preferred brands."""

    brand_ids: list[int] = Field(default_factory=list, max_length=100)

    @field_validator("brand_ids")
    @classmethod
    def _validate_ids(cls, value: list[int]) -> list[int]:
        if any(item < 1 for item in value):
            raise ValueError("All brand_ids must be positive integers.")
        return list(dict.fromkeys(value))
