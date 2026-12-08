"""Reusable, deterministic external merchant search-link provider registry.

Designed so future Phase 19.2 authorized product APIs (Amazon Creators API,
Myntra/AJIO partner feeds) can plug into the same provider identifiers and
domain allowlists without rewriting discovery or frontend code.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
import re
from typing import Literal
from urllib.parse import parse_qsl, quote, urlencode, urlparse

MerchantProviderId = Literal["amazon_india", "myntra", "ajio"]

_CONTROL_OR_URL_NOISE_RE = re.compile(r"https?://\S+|www\.\S+|[\r\n\t<>\"'`]+", re.IGNORECASE)
_MYNTRA_SLUG_NON_ALNUM_RE = re.compile(r"[^a-z0-9]+")


@dataclass(frozen=True, slots=True)
class MerchantSearchLink:
    """Validated external merchant search link safe for frontend navigation."""

    merchant_id: MerchantProviderId
    display_name: str
    cta_label: str
    url: str
    approved_domain: str
    budget_applied: bool
    filter_instruction: str | None = None


@dataclass(frozen=True, slots=True)
class MerchantProviderConfig:
    """Immutable metadata and URL builder specification for an Indian fashion platform."""

    merchant_id: MerchantProviderId
    display_name: str
    cta_label: str
    approved_domain: str
    supported_params: tuple[str, ...]
    supports_budget_filter: bool
    filter_note_when_budget_set: str | None = None

    def to_metadata(self) -> dict[str, object]:
        return {
            "merchant_id": self.merchant_id,
            "display_name": self.display_name,
            "approved_domain": self.approved_domain,
            "supported_params": list(self.supported_params),
            "supports_budget_filter": self.supports_budget_filter,
        }


def sanitize_search_keywords(raw_keywords: str, *, max_length: int = 120) -> str:
    """Sanitize concept search keywords, stripping unsafe URL fragments and excess whitespace."""
    cleaned = _CONTROL_OR_URL_NOISE_RE.sub(" ", raw_keywords or "")
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" ,;-")
    if len(cleaned) > max_length:
        cleaned = cleaned[:max_length].rsplit(" ", 1)[0].strip() or cleaned[:max_length].strip()
    if len(cleaned) < 2:
        raise ValueError("Search keywords must contain at least 2 valid characters.")
    return cleaned


def _to_inr_major_bounds(
    budget_min_minor: int | None,
    budget_max_minor: int | None,
    currency: str,
) -> tuple[int | None, int | None]:
    if (currency or "INR").strip().upper() != "INR":
        return None, None
    min_inr = max(0, math.floor(budget_min_minor / 100)) if budget_min_minor is not None else None
    max_inr = max(0, math.ceil(budget_max_minor / 100)) if budget_max_minor is not None else None
    if min_inr is not None and max_inr is not None and max_inr < min_inr:
        min_inr, max_inr = max_inr, min_inr
    return min_inr, max_inr


def _build_amazon_india_url(
    query: str,
    *,
    budget_min_minor: int | None = None,
    budget_max_minor: int | None = None,
    currency: str = "INR",
) -> tuple[str, bool, str | None]:
    params: dict[str, str] = {"k": query}
    min_inr, max_inr = _to_inr_major_bounds(budget_min_minor, budget_max_minor, currency)
    budget_applied = False
    if min_inr is not None and min_inr > 0:
        params["low-price"] = str(min_inr)
        budget_applied = True
    if max_inr is not None and max_inr > 0:
        params["high-price"] = str(max_inr)
        budget_applied = True
    url = f"https://www.amazon.in/s?{urlencode(params)}"
    note = None
    if (budget_min_minor is not None or budget_max_minor is not None) and not budget_applied:
        note = "Apply price filters on Amazon India if browsing in another currency."
    return url, budget_applied, note


def _build_myntra_url(
    query: str,
    *,
    budget_min_minor: int | None = None,
    budget_max_minor: int | None = None,
    currency: str = "INR",
) -> tuple[str, bool, str | None]:
    slug = _MYNTRA_SLUG_NON_ALNUM_RE.sub("-", query.lower()).strip("-") or "fashion"
    encoded_slug = quote(slug, safe="-")
    encoded_raw = quote(query, safe="")
    url = f"https://www.myntra.com/{encoded_slug}?rawQuery={encoded_raw}"
    note = (
        "Apply your price filter directly on Myntra after opening."
        if (budget_min_minor is not None or budget_max_minor is not None)
        else None
    )
    return url, False, note


def _build_ajio_url(
    query: str,
    *,
    budget_min_minor: int | None = None,
    budget_max_minor: int | None = None,
    currency: str = "INR",
) -> tuple[str, bool, str | None]:
    encoded_text = quote(query, safe="")
    url = f"https://www.ajio.com/search/?text={encoded_text}"
    note = (
        "Apply your price filter directly on AJIO after opening."
        if (budget_min_minor is not None or budget_max_minor is not None)
        else None
    )
    return url, False, note


MERCHANT_PROVIDERS: dict[MerchantProviderId, MerchantProviderConfig] = {
    "amazon_india": MerchantProviderConfig(
        merchant_id="amazon_india",
        display_name="Amazon India",
        cta_label="Search on Amazon",
        approved_domain="www.amazon.in",
        supported_params=("k", "low-price", "high-price"),
        supports_budget_filter=True,
    ),
    "myntra": MerchantProviderConfig(
        merchant_id="myntra",
        display_name="Myntra",
        cta_label="Explore on Myntra",
        approved_domain="www.myntra.com",
        supported_params=("rawQuery",),
        supports_budget_filter=False,
        filter_note_when_budget_set="Apply your price filter directly on Myntra after opening.",
    ),
    "ajio": MerchantProviderConfig(
        merchant_id="ajio",
        display_name="AJIO",
        cta_label="Discover on AJIO",
        approved_domain="www.ajio.com",
        supported_params=("text",),
        supports_budget_filter=False,
        filter_note_when_budget_set="Apply your price filter directly on AJIO after opening.",
    ),
}

_URL_BUILDERS = {
    "amazon_india": _build_amazon_india_url,
    "myntra": _build_myntra_url,
    "ajio": _build_ajio_url,
}

APPROVED_MERCHANT_DOMAINS: frozenset[str] = frozenset(
    provider.approved_domain for provider in MERCHANT_PROVIDERS.values()
)

_UNSAFE_REDIRECT_KEYS = frozenset(
    {"redirect", "redirect_uri", "next", "url", "target", "return", "return_to", "dest", "continue"}
)


def validate_approved_merchant_url(provider_id: MerchantProviderId, url: str) -> str:
    """Strictly verify an external merchant search URL uses HTTPS on its approved domain."""
    provider = MERCHANT_PROVIDERS.get(provider_id)
    if provider is None:
        raise ValueError(f"Unsupported merchant provider: {provider_id!r}")
    if not isinstance(url, str) or not url.strip():
        raise ValueError("Merchant URL cannot be empty.")

    parsed = urlparse(url.strip())
    if parsed.scheme != "https":
        raise ValueError("External merchant URLs must use HTTPS.")
    if parsed.username or parsed.password:
        raise ValueError("External merchant URLs must not contain credentials.")
    if (parsed.hostname or "").lower() != provider.approved_domain:
        raise ValueError(
            f"External merchant domain {parsed.hostname!r} does not match approved domain {provider.approved_domain!r}."
        )
    if parsed.fragment:
        raise ValueError("Unexpected URL fragment in merchant search link.")

    for key, val in parse_qsl(parsed.query, keep_blank_values=True):
        if key.lower() in _UNSAFE_REDIRECT_KEYS or "://" in val:
            raise ValueError(f"Blocked suspicious redirect parameter in merchant URL: {key!r}")

    return url.strip()


def build_merchant_search_link(
    provider_id: MerchantProviderId,
    keywords: str,
    *,
    budget_min_minor: int | None = None,
    budget_max_minor: int | None = None,
    currency: str = "INR",
) -> MerchantSearchLink:
    """Generate and validate a deterministic search link for a single merchant provider."""
    provider = MERCHANT_PROVIDERS.get(provider_id)
    builder = _URL_BUILDERS.get(provider_id)
    if provider is None or builder is None:
        raise ValueError(f"Unsupported merchant provider: {provider_id!r}")

    clean_query = sanitize_search_keywords(keywords)
    raw_url, budget_applied, filter_note = builder(
        clean_query,
        budget_min_minor=budget_min_minor,
        budget_max_minor=budget_max_minor,
        currency=currency,
    )
    safe_url = validate_approved_merchant_url(provider_id, raw_url)
    return MerchantSearchLink(
        merchant_id=provider.merchant_id,
        display_name=provider.display_name,
        cta_label=provider.cta_label,
        url=safe_url,
        approved_domain=provider.approved_domain,
        budget_applied=budget_applied,
        filter_instruction=filter_note,
    )


def build_merchant_links_for_keywords(
    keywords: str,
    *,
    platform: Literal["all", "amazon_india", "myntra", "ajio"] = "all",
    budget_min_minor: int | None = None,
    budget_max_minor: int | None = None,
    currency: str = "INR",
) -> list[MerchantSearchLink]:
    """Generate deterministic merchant links for either all stores or a selected platform."""
    provider_ids: tuple[MerchantProviderId, ...] = (
        ("amazon_india", "myntra", "ajio") if platform == "all" else (platform,)
    )
    return [
        build_merchant_search_link(
            pid,
            keywords,
            budget_min_minor=budget_min_minor,
            budget_max_minor=budget_max_minor,
            currency=currency,
        )
        for pid in provider_ids
    ]


def list_supported_merchant_providers() -> list[dict[str, object]]:
    """Return metadata describing supported external shopping discovery platforms."""
    return [provider.to_metadata() for provider in MERCHANT_PROVIDERS.values()]
