"""Pydantic v2 request and response schemas for the StyleSense API."""

from app.schemas.common import (
    AestheticResponse,
    BrandResponse,
    CalendarEventCreate,
    ClothingItemCreate,
    ClothingItemResponse,
    ClothingItemUpdate,
    ErrorResponse,
    MessageCreate,
    MessageResponse,
    OutfitFeedbackCreate,
    PaginatedResponse,
    PaginationParams,
    PreferenceResponse,
    PreferenceUpdate,
    ProductResponse,
    StyleDNAResponse,
    UserProfileResponse,
)
from app.schemas.health import DatabaseHealthResponse, HealthResponse

__all__ = [
    "AestheticResponse",
    "BrandResponse",
    "CalendarEventCreate",
    "ClothingItemCreate",
    "ClothingItemResponse",
    "ClothingItemUpdate",
    "DatabaseHealthResponse",
    "ErrorResponse",
    "HealthResponse",
    "MessageCreate",
    "MessageResponse",
    "OutfitFeedbackCreate",
    "PaginatedResponse",
    "PaginationParams",
    "PreferenceResponse",
    "PreferenceUpdate",
    "ProductResponse",
    "StyleDNAResponse",
    "UserProfileResponse",
]
