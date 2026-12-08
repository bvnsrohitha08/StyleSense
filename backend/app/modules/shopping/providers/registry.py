"""Central registry and capability introspection for shopping catalog providers."""

from __future__ import annotations

from app.modules.shopping.providers.base import ProviderCapability, ShoppingCatalogProvider
from app.modules.shopping.providers.curated_provider import CuratedCatalogProvider
from app.modules.shopping.providers.future_providers import (
    AffiliateFeedProvider,
    AmazonCreatorsApiProvider,
)
from app.modules.shopping.providers.official_feed_provider import (
    MERCHANT_FEED_SPECS,
    OfficialMerchantFeedProvider,
)


def get_shopping_provider_registry() -> dict[str, ShoppingCatalogProvider]:
    """Instantiate all known shopping catalog providers (active and gated stubs)."""
    providers: list[ShoppingCatalogProvider] = [
        CuratedCatalogProvider(),
        OfficialMerchantFeedProvider(),
        AmazonCreatorsApiProvider(),
        AffiliateFeedProvider(),
    ]
    return {provider.provider_id: provider for provider in providers}


def get_provider(provider_id: str) -> ShoppingCatalogProvider | None:
    """Look up a registered shopping catalog provider by ID."""
    return get_shopping_provider_registry().get((provider_id or "").strip().lower())


def list_provider_capabilities() -> list[ProviderCapability]:
    """Return safe public capability descriptors for all configured catalog providers."""
    return [provider.get_capability() for provider in get_shopping_provider_registry().values()]


def list_merchant_feed_authorizations() -> list[dict[str, object]]:
    """Return non-sensitive authorization audit state for the 8 evaluated Indian merchants."""
    return [
        {
            "merchant_id": spec.merchant_id,
            "display_name": spec.display_name,
            "authorized": spec.authorized,
            "blocker": None if spec.authorized else spec.authorization_blocker,
            "retention_hours": spec.retention_hours,
        }
        for spec in MERCHANT_FEED_SPECS.values()
    ]
