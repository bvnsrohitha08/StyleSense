"""Pluggable shopping catalog provider architecture exports."""

from app.modules.shopping.providers.base import (
    AvailabilityStatus,
    FreshnessStatus,
    NormalizedExternalProduct,
    PricePrecision,
    ProviderCapability,
    ProviderFetchResult,
    ProviderStatus,
    ShoppingCatalogProvider,
)
from app.modules.shopping.providers.curated_provider import (
    CuratedCatalogProvider,
    normalize_merchant_slug,
)
from app.modules.shopping.providers.future_providers import (
    AffiliateFeedProvider,
    AmazonCreatorsApiProvider,
)
from app.modules.shopping.providers.official_feed_provider import (
    MERCHANT_FEED_SPECS,
    MerchantFeedSpec,
    OfficialMerchantFeedProvider,
    is_merchant_catalog_authorized,
    normalize_merchant_feed_item,
    parse_inr_price_to_paise,
    validate_approved_https_url,
)
from app.modules.shopping.providers.registry import (
    get_provider,
    get_shopping_provider_registry,
    list_merchant_feed_authorizations,
    list_provider_capabilities,
)

__all__ = [
    "AffiliateFeedProvider",
    "AmazonCreatorsApiProvider",
    "AvailabilityStatus",
    "CuratedCatalogProvider",
    "FreshnessStatus",
    "MERCHANT_FEED_SPECS",
    "MerchantFeedSpec",
    "NormalizedExternalProduct",
    "OfficialMerchantFeedProvider",
    "PricePrecision",
    "ProviderCapability",
    "ProviderFetchResult",
    "ProviderStatus",
    "ShoppingCatalogProvider",
    "get_provider",
    "get_shopping_provider_registry",
    "is_merchant_catalog_authorized",
    "list_merchant_feed_authorizations",
    "list_provider_capabilities",
    "normalize_merchant_feed_item",
    "normalize_merchant_slug",
    "parse_inr_price_to_paise",
    "validate_approved_https_url",
]
