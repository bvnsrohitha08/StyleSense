"""Pydantic v2 validation and response schemas for outfit calendar planning."""

from __future__ import annotations

from datetime import date, datetime

from pydantic import Field, model_validator

from app.schemas.common import ORMResponseSchema, StrictInputSchema


def _validate_clothing_item_ids(item_ids: list[int]) -> list[int]:
    if not item_ids:
        raise ValueError("clothing_item_ids must contain at least one wardrobe item ID.")
    if any(item_id < 1 for item_id in item_ids):
        raise ValueError("All clothing_item_ids must be positive integers.")
    if len(set(item_ids)) != len(item_ids):
        raise ValueError("Duplicate clothing_item_ids are not allowed.")
    return item_ids


class CalendarEventCreateRequest(StrictInputSchema):
    """Validated payload for scheduling an outfit on the user's calendar."""

    outfit_id: int | None = Field(default=None, ge=1)
    clothing_item_ids: list[int] | None = None
    title: str = Field(min_length=1, max_length=150)
    event_date: date
    occasion: str | None = Field(default=None, max_length=100)
    notes: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def _validate_outfit_source(self) -> "CalendarEventCreateRequest":
        if not self.title.strip():
            raise ValueError("Calendar event title cannot be empty.")
        if self.outfit_id is not None and self.clothing_item_ids is not None:
            raise ValueError("Provide either outfit_id or clothing_item_ids, not both.")
        if self.outfit_id is None and self.clothing_item_ids is None:
            raise ValueError("Either outfit_id or clothing_item_ids must be provided.")
        if self.clothing_item_ids is not None:
            _validate_clothing_item_ids(self.clothing_item_ids)
        return self


class CalendarEventUpdateRequest(StrictInputSchema):
    """Validated payload for updating a scheduled calendar entry."""

    outfit_id: int | None = Field(default=None, ge=1)
    clothing_item_ids: list[int] | None = None
    title: str | None = Field(default=None, min_length=1, max_length=150)
    event_date: date | None = None
    occasion: str | None = Field(default=None, max_length=100)
    notes: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def _validate_updates(self) -> "CalendarEventUpdateRequest":
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided for update.")
        if "outfit_id" in self.model_fields_set and self.outfit_id is None:
            raise ValueError("outfit_id cannot be null when provided.")
        if "clothing_item_ids" in self.model_fields_set:
            if self.clothing_item_ids is None:
                raise ValueError("clothing_item_ids cannot be null when provided.")
            _validate_clothing_item_ids(self.clothing_item_ids)
        if self.outfit_id is not None and self.clothing_item_ids is not None:
            raise ValueError("Provide either outfit_id or clothing_item_ids, not both.")
        if "title" in self.model_fields_set and (self.title is None or not self.title.strip()):
            raise ValueError("Calendar event title cannot be empty.")
        if "event_date" in self.model_fields_set and self.event_date is None:
            raise ValueError("event_date cannot be null when provided.")
        return self


class CalendarOutfitSummary(ORMResponseSchema):
    """Lightweight outfit summary embedded in calendar responses."""

    id: int
    name: str
    occasion: str | None = None
    is_saved: bool


class CalendarEventResponse(ORMResponseSchema):
    """Serialized calendar entry owned by the authenticated user."""

    id: int
    outfit_id: int
    title: str
    event_date: date
    occasion: str | None = None
    notes: str | None = None
    outfit: CalendarOutfitSummary | None = None
    created_at: datetime
    updated_at: datetime
