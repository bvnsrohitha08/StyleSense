"""Official merchant catalog feed provider with strict authorization and SSRF safeguards.

Public HTTP 200 accessibility on retail storefronts does NOT grant commercial or
application-level permission to harvest, cache, or redistribute catalog descriptions
and brand photography. Each merchant entry remains disabled until explicit feed/API
reuse permission is documented and verified.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import html
import ipaddress
import re
import socket
import time
from types import MappingProxyType
from typing import Any
from urllib.parse import urljoin, urlparse

import httpx

from app.modules.shopping.providers.base import (
    AvailabilityStatus,
    NormalizedExternalProduct,
    PricePrecision,
    ProviderCapability,
    ProviderFetchResult,
)

MAX_FEED_BYTES = 2 * 1024 * 1024
MAX_REDIRECTS = 3
DEFAULT_TIMEOUT_SECONDS = 8.0
DEFAULT_MIN_REQUEST_INTERVAL_SECONDS = 0.5
_HTML_TAG_RE = re.compile(r"<[^>]+>")
_WHITESPACE_RE = re.compile(r"\s+")

_CATEGORY_KEYWORD_MAP: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("ethnic", ("kurta", "kurti", "saree", "lehenga", "dupatta", "nehru", "ethnic")),
    ("footwear", ("shoe", "shoes", "sneaker", "loafer", "boot", "sandal", "heel")),
    ("outerwear", ("jacket", "blazer", "coat", "shacket", "cardigan", "overshirt", "bomber")),
    ("activewear", ("active", "gym", "yoga", "legging", "jogger", "track", "sweatshirt", "pullover", "hoodie")),
    ("bottom", ("trouser", "chino", "pant", "jeans", "denim", "skirt", "short", "palazzo")),
    ("accessory", ("belt", "scarf", "bag", "tote", "cap", "hat", "sunglass", "wallet")),
    ("top", ("shirt", "top", "t-shirt", "tee", "blouse", "polo", "sweater", "tunic", "dress")),
)


@dataclass(frozen=True, slots=True)
class MerchantFeedSpec:
    """Explicit authorization and HTTP bounds descriptor for a single merchant feed."""

    merchant_id: str
    display_name: str
    approved_hosts: tuple[str, ...]
    feed_url: str
    authorized: bool
    authorization_blocker: str
    rate_limit_seconds: float = DEFAULT_MIN_REQUEST_INTERVAL_SECONDS
    retention_hours: int = 24


_RAW_MERCHANT_FEED_SPECS: dict[str, MerchantFeedSpec] = {
    "levis_india": MerchantFeedSpec(
        merchant_id="levis_india",
        display_name="Levi's India",
        approved_hosts=("www.levi.in", "levi.in"),
        feed_url="https://www.levi.in/products.json",
        authorized=False,
        authorization_blocker=(
            "Retail Terms of Use restrict site content and imagery to personal, non-commercial use; "
            "robots.txt enforces Crawl-delay: 10 and no written feed/API license is on file."
        ),
    ),
    "fabindia": MerchantFeedSpec(
        merchant_id="fabindia",
        display_name="Fabindia",
        approved_hosts=("www.fabindia.com", "fabindia.com"),
        feed_url="https://www.fabindia.com/products.json",
        authorized=False,
        authorization_blocker=(
            "Terms of Use prohibit automated extraction, data mining, or commercial redistribution "
            "of product descriptions and images without written consent."
        ),
    ),
    "vero_moda": MerchantFeedSpec(
        merchant_id="vero_moda",
        display_name="Vero Moda India",
        approved_hosts=("www.veromoda.in", "veromoda.in"),
        feed_url="https://www.veromoda.in/products.json",
        authorized=False,
        authorization_blocker=(
            "Platform IP and Terms restrict catalog imagery/text to personal shopping; "
            "no authorized affiliate/partner catalog agreement exists."
        ),
    ),
    "jack_and_jones": MerchantFeedSpec(
        merchant_id="jack_and_jones",
        display_name="Jack & Jones India",
        approved_hosts=("www.jackjones.in", "jackjones.in"),
        feed_url="https://www.jackjones.in/products.json",
        authorized=False,
        authorization_blocker=(
            "Platform IP and Terms prohibit automated scraping or external catalog display "
            "without prior written permission from Bestseller India."
        ),
    ),
    "snitch": MerchantFeedSpec(
        merchant_id="snitch",
        display_name="Snitch",
        approved_hosts=("www.snitch.co.in", "snitch.co.in"),
        feed_url="https://www.snitch.co.in/products.json",
        authorized=False,
        authorization_blocker=(
            "Retail Terms restrict automated crawling and commercial display of brand assets; "
            "public storefront JSON endpoint does not constitute redistribution authorization."
        ),
    ),
    "rare_rabbit": MerchantFeedSpec(
        merchant_id="rare_rabbit",
        display_name="Rare Rabbit",
        approved_hosts=("thehouseofrare.com", "www.thehouseofrare.com"),
        feed_url="https://thehouseofrare.com/products.json",
        authorized=False,
        authorization_blocker=(
            "Radhamani Textiles / The House of Rare Terms restrict site assets to personal browsing; "
            "no authorized feed license or affiliate API key is configured."
        ),
    ),
    "nicobar": MerchantFeedSpec(
        merchant_id="nicobar",
        display_name="Nicobar",
        approved_hosts=("www.nicobar.com", "nicobar.com"),
        feed_url="https://www.nicobar.com/products.json",
        authorized=False,
        authorization_blocker=(
            "robots.txt points to Shopify Terms and UCP agent authentication requirements; "
            "unauthenticated catalog caching and image reuse are not explicitly authorized."
        ),
    ),
    "blissclub": MerchantFeedSpec(
        merchant_id="blissclub",
        display_name="Blissclub",
        approved_hosts=("blissclub.com", "www.blissclub.com"),
        feed_url="https://blissclub.com/products.json",
        authorized=False,
        authorization_blocker=(
            "Terms of Use limit content and brand imagery to personal non-commercial use "
            "and disallow automated scraping/republication without permission."
        ),
    ),
}

MERCHANT_FEED_SPECS: Mapping[str, MerchantFeedSpec] = MappingProxyType(_RAW_MERCHANT_FEED_SPECS)


def is_merchant_catalog_authorized(merchant_id: str | None) -> bool:
    """Return True only when an evaluated merchant has documented reuse permission."""
    key = (merchant_id or "").strip().lower()
    spec = MERCHANT_FEED_SPECS.get(key)
    return bool(spec is not None and spec.authorized is True)


def validate_approved_https_url(
    raw_url: str,
    *,
    approved_hosts: tuple[str, ...],
    resolve_dns: bool = False,
) -> str:
    """Validate an HTTPS URL against an explicit host allowlist and private-IP SSRF checks."""
    clean = (raw_url or "").strip()
    if not clean:
        raise ValueError("URL must not be empty.")
    parsed = urlparse(clean)
    if parsed.scheme.lower() != "https":
        raise ValueError("Only HTTPS URLs are permitted.")
    host = (parsed.hostname or "").lower().rstrip(".")
    if not host or parsed.username or parsed.password:
        raise ValueError("Invalid URL authority.")
    normalized_allowlist = {h.lower().rstrip(".") for h in approved_hosts}
    if host not in normalized_allowlist:
        raise ValueError(f"Host '{host}' is not in the approved merchant host allowlist.")

    try:
        ip_obj = ipaddress.ip_address(host)
    except ValueError:
        ip_obj = None

    if ip_obj is not None and (
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_reserved
        or ip_obj.is_multicast
    ):
        raise ValueError("Private or non-routable IP addresses are forbidden.")

    if resolve_dns:
        try:
            addr_infos = socket.getaddrinfo(host, parsed.port or 443, type=socket.SOCK_STREAM)
        except OSError as exc:
            raise ValueError(f"Could not resolve host '{host}'.") from exc
        for info in addr_infos:
            resolved_ip = ipaddress.ip_address(info[4][0])
            if (
                resolved_ip.is_private
                or resolved_ip.is_loopback
                or resolved_ip.is_link_local
                or resolved_ip.is_reserved
                or resolved_ip.is_multicast
            ):
                raise ValueError("Host resolves to a restricted non-public IP address.")
    return clean


def parse_inr_price_to_paise(raw_value: object) -> int | None:
    """Convert a major INR numeric/string value into exact integer paise."""
    if raw_value is None or isinstance(raw_value, bool):
        return None
    if isinstance(raw_value, int):
        if raw_value < 0:
            return None
        return raw_value * 100
    text_val = str(raw_value).strip().replace(",", "")
    if not text_val:
        return None
    try:
        dec = Decimal(text_val)
    except InvalidOperation:
        return None
    if not dec.is_finite() or dec < 0:
        return None
    paise = (dec * Decimal("100")).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return int(paise)


def _strip_html(raw_html: object, *, max_len: int = 500) -> str | None:
    if not isinstance(raw_html, str) or not raw_html.strip():
        return None
    unescaped = html.unescape(raw_html)
    plain = _HTML_TAG_RE.sub(" ", unescaped)
    plain = _WHITESPACE_RE.sub(" ", plain).strip()
    return plain[:max_len] or None


def _normalize_category(product_type: object, title: str, tags: list[str]) -> str:
    combined = " ".join([str(product_type or ""), title, *tags]).lower()
    for category, keywords in _CATEGORY_KEYWORD_MAP:
        if any(kw in combined for kw in keywords):
            return category
    return "top"


def normalize_merchant_feed_item(
    raw_item: dict[str, Any],
    *,
    spec: MerchantFeedSpec,
    fetched_at: datetime,
) -> NormalizedExternalProduct:
    """Normalize a raw merchant feed record strictly without inventing missing fields."""
    if not isinstance(raw_item, dict):
        raise ValueError("Feed item must be a JSON object.")

    ext_id = str(raw_item.get("id") or "").strip()
    title = str(raw_item.get("title") or "").strip()
    handle = str(raw_item.get("handle") or "").strip()
    if not ext_id or not title:
        raise ValueError("Feed item missing required id or title.")

    raw_product_url = str(raw_item.get("product_url") or "").strip()
    if not raw_product_url:
        if not handle or "/" in handle or ".." in handle:
            raise ValueError("Feed item missing valid handle or product_url.")
        base_parsed = urlparse(spec.feed_url)
        raw_product_url = f"https://{base_parsed.netloc}/products/{handle}"

    product_url = validate_approved_https_url(
        raw_product_url,
        approved_hosts=spec.approved_hosts,
    )

    currency = str(raw_item.get("currency") or "INR").strip().upper()
    if currency != "INR":
        raise ValueError(f"Unsupported non-INR currency '{currency}'.")

    variants = raw_item.get("variants")
    variant_prices: list[int] = []
    explicit_availabilities: list[bool] = []
    if isinstance(variants, list):
        for variant in variants:
            if not isinstance(variant, dict):
                continue
            v_price = parse_inr_price_to_paise(variant.get("price"))
            if v_price is not None:
                variant_prices.append(v_price)
            if isinstance(variant.get("available"), bool):
                explicit_availabilities.append(variant["available"])

    price_min: int | None = None
    price_max: int | None = None
    precision: PricePrecision = "unknown"
    if variant_prices:
        low = min(variant_prices)
        high = max(variant_prices)
        price_min = low
        if low == high:
            precision = "exact"
        else:
            precision = "range"
            price_max = high
    else:
        direct_price = parse_inr_price_to_paise(raw_item.get("price"))
        if direct_price is not None:
            price_min = direct_price
            precision = "exact"

    availability: AvailabilityStatus = "unknown"
    if explicit_availabilities:
        availability = "in_stock" if any(explicit_availabilities) else "out_of_stock"
    elif isinstance(raw_item.get("available"), bool):
        availability = "in_stock" if raw_item["available"] else "out_of_stock"

    image_url: str | None = None
    raw_images = raw_item.get("images")
    if isinstance(raw_images, list) and raw_images:
        first_img = raw_images[0]
        candidate = (
            first_img.get("src") if isinstance(first_img, dict) else first_img
        )
        if isinstance(candidate, str) and candidate.strip():
            clean_img = candidate.strip()
            img_parsed = urlparse(clean_img)
            if img_parsed.scheme.lower() == "https" and img_parsed.netloc:
                image_url = clean_img
    elif isinstance(raw_item.get("image_url"), str):
        clean_img = raw_item["image_url"].strip()
        img_parsed = urlparse(clean_img)
        if img_parsed.scheme.lower() == "https" and img_parsed.netloc:
            image_url = clean_img

    raw_tags = raw_item.get("tags")
    tags = (
        [t.strip() for t in raw_tags if isinstance(t, str) and t.strip()]
        if isinstance(raw_tags, list)
        else [
            part.strip()
            for part in str(raw_tags or "").split(",")
            if part.strip()
        ]
    )

    color = str(raw_item.get("color") or "").strip() or None
    return NormalizedExternalProduct(
        external_product_id=ext_id[:160],
        merchant=spec.merchant_id,
        product_name=title[:200],
        brand=str(raw_item.get("vendor") or spec.display_name).strip()[:120],
        category=_normalize_category(raw_item.get("product_type"), title, tags),
        color=color[:60] if color else None,
        aesthetic_tags=tags[:8],
        description=_strip_html(raw_item.get("body_html") or raw_item.get("description")),
        image_url=image_url,
        current_price=price_min,
        price_max=price_max,
        price_precision=precision,
        currency="INR",
        product_url=product_url,
        availability=availability,
        source="official_merchant_feed",
        last_fetched_at=fetched_at,
    )


class OfficialMerchantFeedProvider:
    """Adapter for authorized merchant catalog feeds. Fail-closed unless explicitly permitted."""

    provider_id = "official_merchant_feed"
    display_name = "Official Merchant Feeds"

    def __init__(
        self,
        *,
        specs: Mapping[str, MerchantFeedSpec] | None = None,
        http_client: httpx.Client | None = None,
        resolve_dns: bool | None = None,
        pacing_sleep: bool = True,
    ) -> None:
        self._specs = dict(specs or MERCHANT_FEED_SPECS)
        self._http_client = http_client
        self._resolve_dns = (http_client is None) if resolve_dns is None else resolve_dns
        self._pacing_sleep = pacing_sleep

    @property
    def is_enabled(self) -> bool:
        return any(spec.authorized for spec in self._specs.values())

    def get_capability(self) -> ProviderCapability:
        enabled = self.is_enabled
        return ProviderCapability(
            provider_id=self.provider_id,
            display_name=self.display_name,
            provider_type="merchant_feed",
            status="active" if enabled else "disabled_pending_authorization",
            is_enabled=enabled,
            supports_live_sync=enabled,
            supports_direct_product_links=True,
            attribution_label="Merchant Feed",
            note=(
                "No retail merchant has verified catalog/image redistribution permission yet; "
                "all 8 retail feeds stay disabled and StyleSense falls back to Curated Catalog + Explore Stores."
                if not enabled
                else "Authorized merchant feeds active with rate-limited HTTPS validation."
            ),
        )

    def _safe_get_json(
        self,
        client: httpx.Client,
        url: str,
        *,
        spec: MerchantFeedSpec,
        etag: str | None = None,
        last_modified: str | None = None,
    ) -> tuple[int, dict[str, Any] | None, int | None]:
        current_url = validate_approved_https_url(
            url,
            approved_hosts=spec.approved_hosts,
            resolve_dns=self._resolve_dns,
        )
        headers = {
            "User-Agent": "StyleSense-CatalogSync/1.0 (+https://style-sense-seven.vercel.app)",
            "Accept": "application/json",
        }
        if etag:
            headers["If-None-Match"] = etag
        if last_modified:
            headers["If-Modified-Since"] = last_modified

        for _ in range(MAX_REDIRECTS + 1):
            resp = client.get(current_url, headers=headers, follow_redirects=False)
            if resp.status_code in {301, 302, 303, 307, 308}:
                location = resp.headers.get("location", "").strip()
                if not location:
                    raise ValueError("Redirect missing location header.")
                next_url = urljoin(current_url, location)
                current_url = validate_approved_https_url(
                    next_url,
                    approved_hosts=spec.approved_hosts,
                    resolve_dns=self._resolve_dns,
                )
                continue

            retry_after: int | None = None
            raw_ra = resp.headers.get("retry-after", "").strip()
            if raw_ra.isdigit():
                retry_after = int(raw_ra)

            if resp.status_code in {304, 403, 429}:
                return resp.status_code, None, retry_after

            resp.raise_for_status()
            if len(resp.content) > MAX_FEED_BYTES:
                raise ValueError("Feed response exceeded maximum allowed byte size.")
            data = resp.json()
            if not isinstance(data, dict):
                raise ValueError("Feed payload root must be a JSON object.")
            return resp.status_code, data, retry_after

        raise ValueError("Exceeded maximum allowed HTTP redirects.")

    def fetch_products(
        self,
        *,
        limit: int = 50,
        merchant: str | None = None,
        etag: str | None = None,
        last_modified: str | None = None,
        max_pages: int = 2,
    ) -> ProviderFetchResult:
        target = merchant.strip().lower() if merchant and merchant.strip() else None
        selected = (
            [self._specs[target]] if target and target in self._specs else list(self._specs.values())
        )
        if target and target not in self._specs:
            return ProviderFetchResult(
                provider_id=self.provider_id,
                status="unavailable",
                status_note=f"Unknown merchant '{target}'.",
            )

        authorized_specs = [spec for spec in selected if spec.authorized]
        if not authorized_specs:
            blockers = "; ".join(f"{s.merchant_id}: {s.authorization_blocker}" for s in selected[:3])
            return ProviderFetchResult(
                provider_id=self.provider_id,
                status="disabled_pending_authorization",
                status_note=f"Disabled pending merchant authorization ({blockers})",
            )

        bounded_limit = max(1, min(limit, 200))
        collected: list[NormalizedExternalProduct] = []
        seen_keys: set[tuple[str, str]] = set()
        seen_urls: set[str] = set()
        rejected = 0
        rejected_reasons: list[str] = []
        now_utc = datetime.now(timezone.utc)
        rate_limited = False
        retry_after_max: int | None = None

        owns_client = self._http_client is None
        client = self._http_client or httpx.Client(timeout=DEFAULT_TIMEOUT_SECONDS)
        try:
            for spec in authorized_specs:
                for page in range(1, max(1, min(max_pages, 5)) + 1):
                    if len(collected) >= bounded_limit:
                        break
                    page_url = f"{spec.feed_url}?limit={min(50, bounded_limit)}&page={page}"
                    try:
                        status_code, payload, retry_after = self._safe_get_json(
                            client,
                            page_url,
                            spec=spec,
                            etag=etag if page == 1 else None,
                            last_modified=last_modified if page == 1 else None,
                        )
                    except (httpx.HTTPError, ValueError) as exc:
                        rejected += 1
                        rejected_reasons.append(f"{spec.merchant_id}: {type(exc).__name__}")
                        break

                    if status_code == 304:
                        break
                    if status_code in {403, 429}:
                        rate_limited = True
                        if retry_after is not None:
                            retry_after_max = max(retry_after_max or 0, retry_after)
                        rejected_reasons.append(f"{spec.merchant_id}: HTTP {status_code}")
                        break
                    if payload is None:
                        break

                    raw_products = payload.get("products")
                    if not isinstance(raw_products, list) or not raw_products:
                        break

                    for raw_entry in raw_products:
                        if len(collected) >= bounded_limit:
                            break
                        try:
                            normalized = normalize_merchant_feed_item(
                                raw_entry,
                                spec=spec,
                                fetched_at=now_utc,
                            )
                        except ValueError as exc:
                            rejected += 1
                            rejected_reasons.append(str(exc))
                            continue

                        dedupe_key = (normalized.merchant, normalized.external_product_id)
                        if dedupe_key in seen_keys or normalized.product_url in seen_urls:
                            continue
                        seen_keys.add(dedupe_key)
                        seen_urls.add(normalized.product_url)
                        collected.append(normalized)

                    if self._pacing_sleep and spec.rate_limit_seconds > 0:
                        time.sleep(min(spec.rate_limit_seconds, 2.0))
        finally:
            if owns_client:
                client.close()

        return ProviderFetchResult(
            provider_id=self.provider_id,
            status="unavailable" if rate_limited and not collected else "active",
            items=collected,
            fetched_count=len(collected),
            rejected_count=rejected,
            rejected_reasons=rejected_reasons[:10],
            rate_limited=rate_limited,
            retry_after_seconds=retry_after_max,
            fetched_at=now_utc,
        )
