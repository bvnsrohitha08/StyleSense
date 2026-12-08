"""Disabled extension-point providers for Amazon Creators API and Affiliate Networks."""

from __future__ import annotations

from app.modules.shopping.providers.base import ProviderCapability, ProviderFetchResult


class AmazonCreatorsApiProvider:
    """Extension stub for Amazon India Creators API (OAuth 2.0; successor to PA-API 5.0).

    Disabled until the project owner qualifies for Amazon Associates India
    API keys (>=10 qualifying referred sales in 30 days) and provides OAuth
    credentials. Never returns speculative or fabricated products while disabled.
    """

    provider_id = "amazon_creators_api"
    display_name = "Amazon India (Creators API)"
    is_enabled = False

    def get_capability(self) -> ProviderCapability:
        return ProviderCapability(
            provider_id=self.provider_id,
            display_name=self.display_name,
            provider_type="creator_api",
            status="disabled_missing_credentials",
            is_enabled=False,
            supports_live_sync=False,
            supports_direct_product_links=False,
            attribution_label="Amazon Creators API (Inactive)",
            note=(
                "Disabled: Amazon Creators API requires >=10 qualifying Amazon Associates "
                "sales in 30 days and OAuth 2.0 keys. Explore Stores provides Amazon.in search links."
            ),
        )

    def fetch_products(
        self,
        *,
        limit: int = 50,
        merchant: str | None = None,
    ) -> ProviderFetchResult:
        return ProviderFetchResult(
            provider_id=self.provider_id,
            status="disabled_missing_credentials",
            status_note=(
                "Amazon Creators API credentials are not configured; "
                "using deterministic Explore Stores search links instead."
            ),
        )


class AffiliateFeedProvider:
    """Extension stub for authorized affiliate feeds (Admitad XML/CSV or CJ GraphQL).

    Disabled until the owner registers a publisher account, completes KYC/PAN,
    and receives merchant approval for Myntra or AJIO feeds. Never fabricates items.
    """

    provider_id = "affiliate_network_feed"
    display_name = "Affiliate Network Feeds (Myntra / AJIO)"
    is_enabled = False

    def get_capability(self) -> ProviderCapability:
        return ProviderCapability(
            provider_id=self.provider_id,
            display_name=self.display_name,
            provider_type="affiliate_api",
            status="disabled_missing_credentials",
            is_enabled=False,
            supports_live_sync=False,
            supports_direct_product_links=False,
            attribution_label="Affiliate Feed (Inactive)",
            note=(
                "Disabled: Myntra and AJIO require manual merchant approval on Admitad/CJ. "
                "Explore Stores provides approved search links."
            ),
        )

    def fetch_products(
        self,
        *,
        limit: int = 50,
        merchant: str | None = None,
    ) -> ProviderFetchResult:
        return ProviderFetchResult(
            provider_id=self.provider_id,
            status="disabled_missing_credentials",
            status_note=(
                "Affiliate feed credentials are not configured; "
                "Explore Stores search links remain active."
            ),
        )
