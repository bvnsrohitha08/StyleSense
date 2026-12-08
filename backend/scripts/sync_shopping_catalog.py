"""Controlled CLI synchronization for authorized StyleSense shopping catalog feeds.

Usage (from ``backend/``):
    python -m scripts.sync_shopping_catalog --dry-run
    python -m scripts.sync_shopping_catalog --provider curated_catalog --limit 50
    python -m scripts.sync_shopping_catalog --provider official_merchant_feed --merchant rare_rabbit
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from datetime import datetime, timezone
import sys
from typing import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

import app.db.model_registry  # noqa: F401
from app.database import SessionLocal
from app.modules.preferences.models import Brand
from app.modules.shopping.models import Product
from app.modules.shopping.providers.base import NormalizedExternalProduct, ShoppingCatalogProvider
from app.modules.shopping.providers.registry import get_shopping_provider_registry
from app.modules.shopping.repository import upsert_product
from app.services.database_service import transaction_scope


@dataclass(slots=True)
class CatalogSyncSummary:
    """Idempotent refresh counts and diagnostics returned by ``sync_catalog``."""

    provider_id: str
    status: str
    dry_run: bool
    created: int = 0
    updated: int = 0
    skipped: int = 0
    rejected: int = 0
    status_note: str | None = None
    rejected_reasons: list[str] = field(default_factory=list)


def _to_naive_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is not None:
        return dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def _product_matches_normalized(existing: Product, item: NormalizedExternalProduct) -> bool:
    return (
        existing.name == item.product_name
        and existing.category == item.category
        and existing.color == item.color
        and list(existing.aesthetic_tags or []) == list(item.aesthetic_tags)
        and existing.description == item.description
        and existing.price == item.current_price
        and existing.price_max == item.price_max
        and existing.price_precision == item.price_precision
        and existing.currency == item.currency
        and existing.image_url == item.image_url
        and existing.availability == item.availability
        and existing.source == item.source
        and existing.merchant == item.merchant
        and existing.external_product_id == item.external_product_id
        and _to_naive_utc(existing.last_verified_at) == _to_naive_utc(item.last_fetched_at)
    )


def _resolve_or_create_brand_id(db: Session, brand_name: str, *, dry_run: bool) -> int | None:
    clean_name = (brand_name or "").strip()
    if not clean_name:
        return None
    existing = db.scalars(select(Brand).where(Brand.name == clean_name)).first()
    if existing is not None:
        return existing.id
    if dry_run:
        return None
    created = Brand(name=clean_name, website=None, logo_url=None)
    db.add(created)
    db.flush()
    return created.id


def sync_catalog(
    *,
    provider_id: str = "official_merchant_feed",
    merchant: str | None = None,
    limit: int = 50,
    dry_run: bool = False,
    provider: ShoppingCatalogProvider | None = None,
    session_factory: sessionmaker[Session] | None = None,
) -> CatalogSyncSummary:
    """Synchronize normalized external products from a single registered provider safely.

    Never deletes or deactivates existing catalog records on provider errors, rate limits,
    or partial responses, preserving all existing Product IDs and WishlistItem FKs.
    """
    active_provider = provider or get_shopping_provider_registry().get(provider_id)
    if active_provider is None:
        return CatalogSyncSummary(
            provider_id=provider_id,
            status="unavailable",
            dry_run=dry_run,
            status_note=f"Unknown provider '{provider_id}'.",
        )

    fetch_result = active_provider.fetch_products(limit=limit, merchant=merchant)
    summary = CatalogSyncSummary(
        provider_id=active_provider.provider_id,
        status=fetch_result.status,
        dry_run=dry_run,
        rejected=fetch_result.rejected_count,
        status_note=fetch_result.status_note,
        rejected_reasons=list(fetch_result.rejected_reasons),
    )
    if not fetch_result.items:
        return summary

    factory = session_factory or SessionLocal
    db = factory()
    try:
        if dry_run:
            for item in fetch_result.items:
                existing = db.scalars(
                    select(Product).where(
                        Product.merchant == item.merchant,
                        Product.external_product_id == item.external_product_id,
                    )
                ).first()
                if existing is None:
                    existing = db.scalars(
                        select(Product).where(Product.product_url == item.product_url)
                    ).first()
                if existing is None:
                    summary.created += 1
                elif _product_matches_normalized(existing, item):
                    summary.skipped += 1
                else:
                    summary.updated += 1
            return summary

        with transaction_scope(db):
            for item in fetch_result.items:
                existing = db.scalars(
                    select(Product).where(
                        Product.merchant == item.merchant,
                        Product.external_product_id == item.external_product_id,
                    )
                ).first()
                if existing is None:
                    existing = db.scalars(
                        select(Product).where(Product.product_url == item.product_url)
                    ).first()

                if existing is None:
                    summary.created += 1
                    brand_id = _resolve_or_create_brand_id(db, item.brand, dry_run=False)
                    upsert_product(
                        db,
                        name=item.product_name,
                        category=item.category,
                        product_url=item.product_url,
                        brand_id=brand_id,
                        external_product_id=item.external_product_id,
                        merchant=item.merchant,
                        availability=item.availability,
                        color=item.color,
                        aesthetic_tags=item.aesthetic_tags,
                        description=item.description,
                        price=item.current_price,
                        price_max=item.price_max,
                        price_precision=item.price_precision,
                        currency=item.currency,
                        image_url=item.image_url,
                        source=item.source,
                        last_verified_at=_to_naive_utc(item.last_fetched_at),
                        is_active=True,
                    )
                elif _product_matches_normalized(existing, item):
                    summary.skipped += 1
                else:
                    summary.updated += 1
                    brand_id = existing.brand_id or _resolve_or_create_brand_id(
                        db, item.brand, dry_run=False
                    )
                    upsert_product(
                        db,
                        name=item.product_name,
                        category=item.category,
                        product_url=item.product_url,
                        brand_id=brand_id,
                        external_product_id=item.external_product_id,
                        merchant=item.merchant,
                        availability=item.availability,
                        color=item.color,
                        aesthetic_tags=item.aesthetic_tags,
                        description=item.description,
                        price=item.current_price,
                        price_max=item.price_max,
                        price_precision=item.price_precision,
                        currency=item.currency,
                        image_url=item.image_url,
                        source=item.source,
                        last_verified_at=_to_naive_utc(item.last_fetched_at),
                        is_active=existing.is_active,
                    )
    finally:
        db.close()

    return summary


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Controlled CLI catalog synchronization for StyleSense shopping providers."
    )
    parser.add_argument(
        "--provider",
        default="official_merchant_feed",
        help="Registered provider ID (e.g. official_merchant_feed, curated_catalog).",
    )
    parser.add_argument(
        "--merchant",
        default=None,
        help="Optional merchant slug filter (e.g. rare_rabbit, levis_india).",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=50,
        help="Maximum products to process per run (1..200).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate and report planned changes without mutating the database.",
    )
    args = parser.parse_args(argv)
    bounded_limit = max(1, min(args.limit, 200))

    summary = sync_catalog(
        provider_id=args.provider,
        merchant=args.merchant,
        limit=bounded_limit,
        dry_run=args.dry_run,
    )
    print(
        f"Sync [{summary.provider_id}] status={summary.status} dry_run={summary.dry_run}: "
        f"created={summary.created}, updated={summary.updated}, "
        f"skipped={summary.skipped}, rejected={summary.rejected}"
    )
    if summary.status_note:
        print(f"Note: {summary.status_note}")
    return 0 if summary.status in {"active", "disabled_pending_authorization", "disabled_missing_credentials"} else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
