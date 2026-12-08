"""Provider interfaces, normalized product schemas, and capability contracts."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field

AvailabilityStatus = Literal["in_stock", "out_of_stock", "unknown"]
PricePrecision = Literal["exact", "starting_from", "range", "unknown"]
ProviderStatus = Literal[
    "active",
    "disabled_pending_authorization",
    "disabled_missing_credentials",
    "unavailable",
]
FreshnessStatus = Literal[
    "curated_snapshot",
    "recent",
    "stale",
    "unavailable",
    "demonstration",
]


class NormalizedExternalProduct(BaseModel):
    """Canonical normalized fashion product contract independent of upstream source."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    external_product_id: str = Field(min_length=1, max_length=160)
    merchant: str = Field(min_length=1, max_length=80)
    product_name: str = Field(min_length=1, max_length=200)
    brand: str = Field(min_length=1, max_length=120)
    category: str = Field(min_length=1, max_length=80)
    color: str | None = Field(default=None, max_length=60)
    aesthetic_tags: list[str] = Field(default_factory=list, max_length=12)
    description: str | None = Field(default=None, max_length=2000)
    image_url: str | None = None
    current_price: int | None = Field(default=None, ge=0)
    price_max: int | None = Field(default=None, ge=0)
    price_precision: PricePrecision = "unknown"
    currency: str = Field(default="INR", min_length=3, max_length=3)
    product_url: str = Field(min_length=1)
    availability: AvailabilityStatus = "unknown"
    source: str = Field(min_length=1, max_length=100)
    last_fetched_at: datetime | None = None


class ProviderCapability(BaseModel):
    """Public-safe capability descriptor for a catalog or discovery provider."""

    provider_id: str
    display_name: str
    provider_type: Literal["curated_snapshot", "merchant_feed", "affiliate_api", "creator_api"]
    status: ProviderStatus
    is_enabled: bool
    supports_live_sync: bool = False
    supports_direct_product_links: bool = True
    attribution_label: str
    note: str | None = None


class ProviderFetchResult(BaseModel):
    """Outcome summary returned by a single provider synchronization pass."""

    provider_id: str
    status: ProviderStatus
    items: list[NormalizedExternalProduct] = Field(default_factory=list)
    fetched_count: int = 0
    rejected_count: int = 0
    rejected_reasons: list[str] = Field(default_factory=list)
    status_note: str | None = None
    rate_limited: bool = False
    retry_after_seconds: int | None = None
    fetched_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ShoppingCatalogProvider(Protocol):
    """Protocol implemented by every pluggable StyleSense shopping catalog provider."""

    provider_id: str
    display_name: str
    is_enabled: bool

    def get_capability(self) -> ProviderCapability:
        """Return safe capability and authorization metadata."""

    def fetch_products(
        self,
        *,
        limit: int = 50,
        merchant: str | None = None,
    ) -> ProviderFetchResult:
        """Retrieve normalized products when authorized, or fail closed without fabricating items."""
