"""Curated snapshot catalog provider backed by curated_catalog.json."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path

from app.config import BACKEND_DIR
from app.modules.shopping.providers.base import (
    NormalizedExternalProduct,
    ProviderCapability,
    ProviderFetchResult,
)
from app.modules.shopping.providers.official_feed_provider import (
    is_merchant_catalog_authorized,
)


def normalize_merchant_slug(raw_name: str | None) -> str:
    """Convert a merchant or brand label into a stable lowercase snake_case slug."""
    cleaned = (raw_name or "").strip().lower()
    if cleaned in {"levi's", "levis", "levi's india", "levis india"}:
        return "levis_india"
    chars: list[str] = []
    prev_sep = False
    for ch in cleaned:
        if ch.isalnum():
            chars.append(ch)
            prev_sep = False
        elif not prev_sep:
            chars.append("_")
            prev_sep = True
    return "".join(chars).strip("_") or "unknown_merchant"


def _parse_iso_dt(raw: object) -> datetime | None:
    if not isinstance(raw, str) or not raw.strip():
        return None
    normalized = raw.strip()
    if normalized.endswith("Z"):
        normalized = normalized[:-1] + "+00:00"
    dt = datetime.fromisoformat(normalized)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


class CuratedCatalogProvider:
    """Active baseline provider serving the reviewed local curated catalog snapshot."""

    provider_id = "curated_catalog"
    display_name = "Curated Catalog Snapshot"
    is_enabled = False

    def __init__(self, *, catalog_path: Path | None = None) -> None:
        self._catalog_path = catalog_path or (BACKEND_DIR / "seeds" / "curated_catalog.json")

    def get_capability(self) -> ProviderCapability:
        return ProviderCapability(
            provider_id=self.provider_id,
            display_name=self.display_name,
            provider_type="curated_snapshot",
            status="disabled_pending_authorization",
            is_enabled=False,
            supports_live_sync=False,
            supports_direct_product_links=True,
            attribution_label="Catalog Snapshot",
            note=(
                "Suppressed pending merchant catalog and image reuse authorization; "
                "Explore Stores search links remain active."
            ),
        )

    def fetch_products(
        self,
        *,
        limit: int = 50,
        merchant: str | None = None,
    ) -> ProviderFetchResult:
        if not self._catalog_path.is_file():
            return ProviderFetchResult(
                provider_id=self.provider_id,
                status="unavailable",
                status_note="Curated catalog snapshot file is missing.",
            )

        raw_items = json.loads(self._catalog_path.read_text(encoding="utf-8"))
        if not isinstance(raw_items, list):
            return ProviderFetchResult(
                provider_id=self.provider_id,
                status="unavailable",
                status_note="Curated catalog JSON payload is invalid.",
            )

        target_merchant = merchant.strip().lower() if merchant and merchant.strip() else None
        normalized_items: list[NormalizedExternalProduct] = []
        rejected = 0
        rejected_reasons: list[str] = []

        for idx, entry in enumerate(raw_items):
            if len(normalized_items) >= max(1, limit):
                break
            if not isinstance(entry, dict):
                rejected += 1
                rejected_reasons.append(f"entry[{idx}]: not an object")
                continue

            brand_name = str(entry.get("brand_name") or "").strip()
            merchant_slug = normalize_merchant_slug(str(entry.get("merchant") or brand_name))
            if target_merchant and merchant_slug != target_merchant:
                continue
            if not is_merchant_catalog_authorized(merchant_slug):
                rejected += 1
                rejected_reasons.append(
                    f"entry[{idx}] ({merchant_slug}): catalog/image reuse permission unresolved"
                )
                continue

            product_url = str(entry.get("product_url") or "").strip()
            if not product_url.startswith("https://") or "example.com" in product_url.lower():
                rejected += 1
                rejected_reasons.append(f"entry[{idx}]: invalid product_url")
                continue

            ext_id = (
                str(entry.get("external_product_id") or "").strip()
                or product_url.rstrip("/").rsplit("/", 1)[-1][:120]
            )
            raw_price = entry.get("price")
            price_val = int(raw_price) if raw_price is not None else None
            normalized_items.append(
                NormalizedExternalProduct(
                    external_product_id=ext_id,
                    merchant=merchant_slug,
                    product_name=str(entry.get("name") or "").strip(),
                    brand=brand_name or merchant_slug,
                    category=str(entry.get("category") or "top").strip().lower(),
                    color=str(entry.get("color") or "").strip() or None,
                    aesthetic_tags=[
                        str(t).strip()
                        for t in (entry.get("aesthetic_tags") or [])
                        if isinstance(t, str) and t.strip()
                    ],
                    description=str(entry.get("description") or "").strip() or None,
                    image_url=str(entry.get("image_url") or "").strip() or None,
                    current_price=price_val,
                    price_precision="exact" if price_val is not None else "unknown",
                    currency=str(entry.get("currency") or "INR").strip().upper(),
                    product_url=product_url,
                    availability="unknown",
                    source="curated_catalog",
                    last_fetched_at=_parse_iso_dt(entry.get("last_verified_at")),
                )
            )

        note = (
            "Loaded curated catalog snapshot without modifying upstream verification dates."
            if normalized_items
            else (
                "All 28 curated snapshot entries remain suppressed pending merchant "
                "catalog/image reuse authorization; Explore Stores search links remain active."
            )
        )
        return ProviderFetchResult(
            provider_id=self.provider_id,
            status="active" if normalized_items else "disabled_pending_authorization",
            items=normalized_items,
            fetched_count=len(normalized_items),
            rejected_count=rejected,
            rejected_reasons=rejected_reasons[:10],
            status_note=note,
        )
