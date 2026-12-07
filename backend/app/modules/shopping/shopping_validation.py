"""Pydantic v2 validation and response schemas for user shopping list items."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from app.schemas.common import StrictInputSchema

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
    name: str
    category: str
    description: str | None = None
    price: int | None = None
    currency: str
    product_url: str
    image_url: str | None = None
    source: str | None = None
    is_demonstration: bool = False
    is_verified: bool = False
    notes: str | None = None
    status: ShoppingItemStatus
    created_at: datetime
    updated_at: datetime
