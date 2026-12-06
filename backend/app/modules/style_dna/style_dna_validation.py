"""Pydantic v2 validation schemas for Style DNA, aesthetics, and body profile endpoints."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import Field, field_validator, model_validator

from app.schemas.common import ORMResponseSchema, StrictInputSchema


def _clean_string_list(values: list[str] | None, *, field_name: str, max_item_len: int = 50) -> list[str] | None:
    if values is None:
        return None
    if len(values) > 50:
        raise ValueError(f"{field_name} cannot contain more than 50 items.")
    cleaned: list[str] = []
    seen: set[str] = set()
    for item in values:
        stripped = item.strip()
        if not stripped:
            continue
        if len(stripped) > max_item_len:
            raise ValueError(f"Each item in {field_name} must be at most {max_item_len} characters.")
        key = stripped.lower()
        if key not in seen:
            seen.add(key)
            cleaned.append(stripped)
    return cleaned


class StyleDNACreateOrReplaceRequest(StrictInputSchema):
    """Validated payload for creating or replacing the user's Style DNA profile."""

    user_type: str | None = Field(default=None, max_length=100)
    preferred_colors: list[str] = Field(default_factory=list)
    style_description: str | None = Field(default=None, max_length=2000)

    @field_validator("preferred_colors")
    @classmethod
    def _validate_colors(cls, value: list[str]) -> list[str]:
        cleaned = _clean_string_list(value, field_name="preferred_colors")
        return cleaned if cleaned is not None else []


class StyleDNAPatchRequest(StrictInputSchema):
    """Validated payload for partially updating the user's Style DNA profile."""

    user_type: str | None = Field(default=None, max_length=100)
    preferred_colors: list[str] | None = None
    style_description: str | None = Field(default=None, max_length=2000)

    @field_validator("preferred_colors")
    @classmethod
    def _validate_colors(cls, value: list[str] | None) -> list[str] | None:
        return _clean_string_list(value, field_name="preferred_colors")

    @model_validator(mode="after")
    def _require_at_least_one_field(self) -> "StyleDNAPatchRequest":
        if not self.model_fields_set:
            raise ValueError("At least one Style DNA field must be provided.")
        return self


class UserAestheticsUpdateRequest(StrictInputSchema):
    """Validated payload for replacing the user's selected fashion aesthetics."""

    aesthetic_ids: list[int] = Field(default_factory=list, max_length=100)

    @field_validator("aesthetic_ids")
    @classmethod
    def _validate_ids(cls, value: list[int]) -> list[int]:
        if any(item < 1 for item in value):
            raise ValueError("All aesthetic_ids must be positive integers.")
        return list(dict.fromkeys(value))


class BodyAnalysisCreateRequest(StrictInputSchema):
    """Validated payload for creating a user body-profile analysis record."""

    image_url: str | None = Field(default=None, max_length=2000)
    proportion_summary: dict[str, Any] | None = None
    analysis_description: str | None = Field(default=None, max_length=4000)
    user_confirmed: bool = False
    consent_at: datetime | None = None

    @model_validator(mode="after")
    def _validate_body_analysis(self) -> "BodyAnalysisCreateRequest":
        if self.image_url is not None and not self.image_url:
            self.image_url = None
        if self.image_url is not None and self.consent_at is None:
            raise ValueError("Explicit consent_at timestamp is required when image_url is provided.")
        if (
            self.proportion_summary is None
            and self.analysis_description is None
            and self.image_url is None
        ):
            raise ValueError(
                "At least one of proportion_summary, analysis_description, or image_url is required."
            )
        return self


class BodyAnalysisUpdateRequest(StrictInputSchema):
    """Validated payload for updating an owned body-profile analysis record."""

    proportion_summary: dict[str, Any] | None = None
    analysis_description: str | None = Field(default=None, max_length=4000)
    user_confirmed: bool | None = None

    @model_validator(mode="after")
    def _require_at_least_one_field(self) -> "BodyAnalysisUpdateRequest":
        if (
            self.proportion_summary is None
            and self.analysis_description is None
            and self.user_confirmed is None
        ):
            raise ValueError("At least one field must be provided.")
        return self


class BodyAnalysisResponse(ORMResponseSchema):
    """Safe response representation of a user's body-profile analysis record."""

    id: int
    image_url: str | None = None
    proportion_summary: dict[str, Any] | None = None
    analysis_description: str | None = None
    user_confirmed: bool
    consent_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
