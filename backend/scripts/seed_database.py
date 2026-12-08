"""Idempotent database seeding CLI for StyleSense catalog and demo data.

Supported commands (from ``backend/``):
    python -m scripts.seed_database --catalog-only
    python -m scripts.seed_database --demo
"""

from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import date, datetime, timezone
import json
from pathlib import Path
import sys
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

import app.db.model_registry  # noqa: F401
from app.ai.rag.models import KnowledgeChunk, KnowledgeDocument
from app.ai.rag.repository import SHARED_NAMESPACE, user_namespace
from app.config import BACKEND_DIR, settings
from app.database import SessionLocal
from app.modules.assistant.models import Conversation, Message
from app.modules.auth.models import User
from app.modules.calendar.models import CalendarEvent
from app.modules.closet.models import ClothingItem
from app.modules.preferences.models import Brand, Preference, UserBrand
from app.modules.recommendations.models import Outfit, OutfitFeedback, OutfitItem
from app.modules.shopping.models import Product, WishlistItem
from app.modules.style_dna.models import Aesthetic, StyleDNA, UserAesthetic
from app.services.database_service import transaction_scope

UNUSABLE_DEMO_PASSWORD_HASH = "!unusable-demo-password-hash-do-not-login"

AESTHETIC_CATALOG: list[tuple[str, str]] = [
    ("Minimalist", "Clean silhouettes, neutral palettes, and intentional basics."),
    ("Streetwear", "Relaxed proportions, graphic accents, and sneaker-driven layers."),
    ("Old Money", "Tailored heritage pieces, muted tones, and understated fabrics."),
    ("Casual", "Everyday comfortable staples designed for effortless rotation."),
    ("Smart Casual", "Polished yet approachable combinations bridging work and leisure."),
    ("Formal", "Structured suiting, eveningwear, and refined occasion garments."),
    ("Athleisure", "Performance-inspired layers adapted for daily comfort."),
    ("Vintage", "Retro silhouettes, nostalgic textures, and heritage washes."),
    ("Bohemian", "Flowing shapes, earthy hues, and artisanal woven textures."),
    ("Y2K", "Playful early-2000s proportions, statement trims, and bold contrasts."),
    ("Classic", "Timeless wardrobe anchors built around enduring tailoring."),
    ("Contemporary", "Modern architectural cuts and seasonal editorial balance."),
]

BRAND_CATALOG: list[tuple[str, str]] = [
    ("Fabindia", "https://example.com/brands/fabindia"),
    ("Zara", "https://example.com/brands/zara"),
    ("Uniqlo", "https://example.com/brands/uniqlo"),
    ("H&M", "https://example.com/brands/hm"),
    ("Mango", "https://example.com/brands/mango"),
    ("Levi's", "https://example.com/brands/levis"),
    ("Nike", "https://example.com/brands/nike"),
    ("Adidas", "https://example.com/brands/adidas"),
    ("Westside", "https://example.com/brands/westside"),
    ("Marks & Spencer", "https://example.com/brands/marks-and-spencer"),
]

PRODUCT_TEMPLATES: list[tuple[str, str, str, int | None]] = [
    ("Demo Cotton Relaxed Shirt", "top", "Uniqlo", 199900),
    ("Demo Tailored Linen Trousers", "bottom", "Zara", 349900),
    ("Demo Heritage Kurta", "ethnic", "Fabindia", 249900),
    ("Demo Classic Straight Jeans", "bottom", "Levi's", 329900),
    ("Demo Minimalist Wool Blazer", "outerwear", "Marks & Spencer", 699900),
    ("Demo Everyday Ribbed Tee", "top", "H&M", 99900),
    ("Demo Pleated Midi Skirt", "bottom", "Mango", 299900),
    ("Demo Breathable Running Tee", "activewear", "Nike", 179900),
    ("Demo Court Lifestyle Sneakers", "footwear", "Adidas", 549900),
    ("Demo Woven Loafers", "footwear", "Westside", 279900),
    ("Demo Oversized Poplin Shirt", "top", "Zara", 259900),
    ("Demo Cotton Chino Shorts", "bottom", "Uniqlo", 189900),
    ("Demo Handloom Dupatta", "accessory", "Fabindia", 149900),
    ("Demo Structured Tote Bag", "accessory", "Mango", 319900),
    ("Demo Lightweight Trench Coat", "outerwear", "Marks & Spencer", 799900),
    ("Demo Fleece Zip Hoodie", "outerwear", "Nike", 399900),
    ("Demo Relaxed Denim Jacket", "outerwear", "Levi's", 459900),
    ("Demo Knit Polo Sweater", "top", "H&M", 219900),
    ("Demo Track Training Joggers", "activewear", "Adidas", 289900),
    ("Demo Artisan Linen Tunic", "top", "Westside", None),
]


def _bump(counts: dict[str, dict[str, int]], table: str, action: str) -> None:
    counts[table][action] += 1


def seed_reference_catalog(
    db: Session,
    counts: dict[str, dict[str, int]],
) -> dict[str, Any]:
    """Seed canonical aesthetics and brands idempotently (safe for production).

    Preserves existing rows and primary keys and never inserts demonstration users
    or fictional catalog products.
    """
    aesthetics_by_name: dict[str, Aesthetic] = {}
    for name, description in AESTHETIC_CATALOG:
        existing = db.scalars(select(Aesthetic).where(Aesthetic.name == name)).first()
        if existing is None:
            record = Aesthetic(
                name=name,
                description=description,
                image_url=f"https://example.com/aesthetics/{name.lower().replace(' ', '-')}.jpg",
            )
            db.add(record)
            db.flush()
            aesthetics_by_name[name] = record
            _bump(counts, "aesthetics", "created")
        else:
            aesthetics_by_name[name] = existing
            _bump(counts, "aesthetics", "skipped")

    brands_by_name: dict[str, Brand] = {}
    for name, website in BRAND_CATALOG:
        existing_brand = db.scalars(select(Brand).where(Brand.name == name)).first()
        if existing_brand is None:
            brand = Brand(
                name=name,
                website=website,
                logo_url=f"https://example.com/logos/{name.lower().replace(' ', '-')}.png",
            )
            db.add(brand)
            db.flush()
            brands_by_name[name] = brand
            _bump(counts, "brands", "created")
        else:
            brands_by_name[name] = existing_brand
            _bump(counts, "brands", "skipped")

    return {
        "aesthetics": aesthetics_by_name,
        "brands": brands_by_name,
    }


def _parse_iso_utc(raw: str | None) -> datetime | None:
    if not raw or not isinstance(raw, str):
        return None
    normalized = raw.strip()
    if normalized.endswith("Z"):
        normalized = normalized[:-1] + "+00:00"
    dt = datetime.fromisoformat(normalized)
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def seed_curated_catalog(
    db: Session,
    counts: dict[str, dict[str, int]],
    *,
    catalog_path: Path | None = None,
) -> dict[str, list[Product]]:
    """Seed verified non-demonstration catalog products idempotently (safe for production).

    Ensures curated brands exist, inserts missing products, and updates changed
    attributes in place while preserving existing primary keys and wishlist links.
    """
    path = catalog_path or (BACKEND_DIR / "seeds" / "curated_catalog.json")
    if not path.is_file():
        return {"curated_products": []}

    raw_items = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw_items, list):
        raise ValueError("curated_catalog.json must contain a JSON array.")

    brands_by_name: dict[str, Brand] = {
        brand.name: brand for brand in db.scalars(select(Brand)).all()
    }
    reference_brand_names = {name for name, _ in BRAND_CATALOG}
    accounted_curated_brands: set[str] = set()
    curated_products: list[Product] = []

    from app.modules.shopping.providers import (
        is_merchant_catalog_authorized,
        normalize_merchant_slug,
    )

    for entry in raw_items:
        product_url = str(entry.get("product_url") or "").strip()
        source = str(entry.get("source") or "curated_catalog").strip()
        if not product_url or source == "demo_catalog" or "example.com" in product_url.lower():
            continue

        brand_name = str(entry.get("brand_name") or "").strip()
        brand_obj = brands_by_name.get(brand_name) if brand_name else None
        if brand_name and brand_obj is None:
            brand_website = str(entry.get("brand_website") or "").strip() or None
            brand_obj = Brand(
                name=brand_name,
                website=brand_website,
                logo_url=None,
            )
            db.add(brand_obj)
            db.flush()
            brands_by_name[brand_name] = brand_obj
            accounted_curated_brands.add(brand_name)
            _bump(counts, "brands", "created")
        elif (
            brand_name
            and brand_name not in reference_brand_names
            and brand_name not in accounted_curated_brands
        ):
            accounted_curated_brands.add(brand_name)
            _bump(counts, "brands", "skipped")

        verified_dt = _parse_iso_utc(entry.get("last_verified_at"))
        color = str(entry.get("color") or "").strip() or None
        aesthetic_tags = [
            str(tag).strip()
            for tag in (entry.get("aesthetic_tags") or [])
            if str(tag).strip()
        ]
        description = str(entry.get("description") or "").strip() or None
        raw_price = entry.get("price")
        price = int(raw_price) if raw_price is not None else None
        raw_price_max = entry.get("price_max")
        price_max = int(raw_price_max) if raw_price_max is not None else None
        price_precision = str(entry.get("price_precision") or "exact").strip().lower()
        currency = str(entry.get("currency") or "INR").strip().upper()
        image_url = str(entry.get("image_url") or "").strip() or None
        name = str(entry.get("name") or "").strip()
        category = str(entry.get("category") or "").strip()
        is_active = bool(entry.get("is_active", True))
        merchant_slug = normalize_merchant_slug(str(entry.get("merchant") or brand_name or ""))
        ext_id = (
            str(entry.get("external_product_id") or "").strip()
            or product_url.rstrip("/").rsplit("/", 1)[-1][:120]
            or None
        )
        availability = str(entry.get("availability") or "unknown").strip().lower()
        permitted = is_merchant_catalog_authorized(merchant_slug)

        existing = db.scalars(select(Product).where(Product.product_url == product_url)).first()
        if not permitted:
            # Permission unresolved: do not seed new rows on fresh DBs, and suppress
            # existing rows in place without deleting Product.id or WishlistItem FKs.
            if existing is None:
                _bump(counts, "curated_products", "skipped")
                continue
            target_brand_id = brand_obj.id if brand_obj is not None else existing.brand_id
            already_suppressed = (
                existing.brand_id == target_brand_id
                and existing.external_product_id == ext_id
                and existing.merchant == merchant_slug
                and existing.availability == "unknown"
                and existing.description is None
                and existing.image_url is None
                and existing.last_verified_at is None
                and bool(existing.is_active) is False
            )
            if already_suppressed:
                _bump(counts, "curated_products", "skipped")
            else:
                existing.brand_id = target_brand_id
                existing.external_product_id = ext_id
                existing.merchant = merchant_slug
                existing.availability = "unknown"
                existing.description = None
                existing.image_url = None
                existing.last_verified_at = None
                existing.is_active = False
                db.flush()
                _bump(counts, "curated_products", "updated")
            curated_products.append(existing)
            continue

        if existing is None:
            product = Product(
                brand_id=brand_obj.id if brand_obj is not None else None,
                external_product_id=ext_id,
                merchant=merchant_slug,
                availability=availability,
                name=name,
                category=category,
                color=color,
                aesthetic_tags=aesthetic_tags,
                description=description,
                price=price,
                price_max=price_max,
                price_precision=price_precision,
                currency=currency,
                product_url=product_url,
                image_url=image_url,
                source=source,
                last_verified_at=verified_dt,
                is_active=is_active,
            )
            db.add(product)
            db.flush()
            curated_products.append(product)
            _bump(counts, "curated_products", "created")
        else:
            existing_verified = existing.last_verified_at
            if existing_verified is not None and existing_verified.tzinfo is not None:
                existing_verified = existing_verified.astimezone(timezone.utc).replace(tzinfo=None)
            target_brand_id = brand_obj.id if brand_obj is not None else None
            changed = (
                existing.brand_id != target_brand_id
                or existing.external_product_id != ext_id
                or existing.merchant != merchant_slug
                or existing.availability != availability
                or existing.name != name
                or existing.category != category
                or existing.color != color
                or list(existing.aesthetic_tags or []) != aesthetic_tags
                or existing.description != description
                or existing.price != price
                or existing.price_max != price_max
                or existing.price_precision != price_precision
                or existing.currency != currency
                or existing.image_url != image_url
                or existing.source != source
                or existing_verified != verified_dt
                or bool(existing.is_active) != is_active
            )
            if changed:
                existing.brand_id = target_brand_id
                existing.external_product_id = ext_id
                existing.merchant = merchant_slug
                existing.availability = availability
                existing.name = name
                existing.category = category
                existing.color = color
                existing.aesthetic_tags = aesthetic_tags
                existing.description = description
                existing.price = price
                existing.price_max = price_max
                existing.price_precision = price_precision
                existing.currency = currency
                existing.image_url = image_url
                existing.source = source
                existing.last_verified_at = verified_dt
                existing.is_active = is_active
                db.flush()
                _bump(counts, "curated_products", "updated")
            else:
                _bump(counts, "curated_products", "skipped")
            curated_products.append(existing)

    return {"curated_products": curated_products}


def seed_catalog(db: Session, counts: dict[str, dict[str, int]]) -> dict[str, Any]:
    """Seed shared aesthetics, brands, and fictional demonstration products idempotently."""
    reference = seed_reference_catalog(db, counts)
    aesthetics_by_name = reference["aesthetics"]
    brands_by_name = reference["brands"]

    products_list: list[Product] = []
    for idx, (name, category, brand_name, price) in enumerate(PRODUCT_TEMPLATES, start=1):
        product_url = f"https://example.com/products/demo-product-{idx:02d}"
        existing_product = db.scalars(
            select(Product).where(Product.product_url == product_url)
        ).first()
        if existing_product is None:
            product = Product(
                brand_id=brands_by_name[brand_name].id,
                name=name,
                category=category,
                description=f"Fictional demonstration catalog item: {name}.",
                price=price,
                currency="INR",
                product_url=product_url,
                image_url=f"https://example.com/images/demo-product-{idx:02d}.jpg",
                source="demo_catalog",
                is_active=True,
            )
            db.add(product)
            db.flush()
            products_list.append(product)
            _bump(counts, "products", "created")
        else:
            products_list.append(existing_product)
            _bump(counts, "products", "skipped")

    return {
        "aesthetics": aesthetics_by_name,
        "brands": brands_by_name,
        "products": products_list,
    }


def _ensure_demo_user(
    db: Session,
    counts: dict[str, dict[str, int]],
    *,
    name: str,
    email: str,
) -> User:
    user = db.scalars(select(User).where(User.email == email)).first()
    if user is None:
        user = User(
            name=name,
            email=email,
            password_hash=UNUSABLE_DEMO_PASSWORD_HASH,
            is_active=False,
        )
        db.add(user)
        db.flush()
        _bump(counts, "users", "created")
    else:
        _bump(counts, "users", "skipped")
    return user


def seed_demo_data(
    db: Session,
    catalog: dict[str, Any],
    counts: dict[str, dict[str, int]],
) -> None:
    """Seed fictional demonstration users and module records idempotently."""
    aesthetics_by_name: dict[str, Aesthetic] = catalog["aesthetics"]
    brands_by_name: dict[str, Brand] = catalog["brands"]
    products: list[Product] = catalog["products"]

    demo_specs = [
        {
            "name": "Maya Demo",
            "email": "maya.demo@example.com",
            "user_type": "Creative Professional",
            "colors": ["ivory", "olive", "terracotta"],
            "style_desc": "Relaxed minimalist layers with breathable natural textiles.",
            "aesthetics": ["Minimalist", "Smart Casual", "Contemporary"],
            "brands": ["Uniqlo", "Fabindia", "Mango"],
            "fabrics": ["linen", "cotton"],
            "fit": "relaxed",
            "comfort": {"breathability": "high", "stretch": "medium"},
            "budget": (150000, 500000),
            "items": [
                ("Ivory Linen Shirt", "top", "shirt", "ivory", "linen", "Uniqlo", "M"),
                ("Olive Tailored Trousers", "bottom", "trousers", "olive", "cotton", "Mango", "M"),
                ("Sand Cotton Kurta", "ethnic", "kurta", "beige", "cotton", "Fabindia", "M"),
                ("Charcoal Structured Blazer", "outerwear", "blazer", "charcoal", "wool", "Zara", "M"),
                ("White Leather Sneakers", "footwear", "sneakers", "white", "leather", "Adidas", "39"),
                ("Terracotta Midi Skirt", "bottom", "skirt", "terracotta", "linen", "Mango", "M"),
                ("Navy Ribbed Tank", "top", "tank", "navy", "cotton", "H&M", "M"),
                ("Tan Woven Loafers", "footwear", "loafers", "tan", "leather", "Westside", "39"),
                ("Indigo Straight Jeans", "bottom", "jeans", "indigo", "denim", "Levi's", "30"),
                ("Cream Trench Coat", "outerwear", "coat", "cream", "cotton", "Marks & Spencer", "M"),
            ],
            "outfits": [
                ("Studio Morning", "work", "Breathable linen shirt balanced with olive trousers.", [0, 1, 7], True),
                ("Gallery Weekend", "casual", "Relaxed indigo denim layered under a light trench.", [6, 8, 9, 4], True),
                ("Festive Brunch", "festive", "Handloom kurta paired with tan loafers.", [2, 7], False),
            ],
            "events": [
                ("Client Design Review", date(2026, 12, 14), "work", 0),
                ("Weekend Gallery Visit", date(2026, 12, 19), "casual", 1),
                ("Family Sunday Brunch", date(2026, 12, 20), "festive", 2),
            ],
            "wishlist_indices": [0, 2, 6],
        },
        {
            "name": "Arjun Demo",
            "email": "arjun.demo@example.com",
            "user_type": "Tech Founder",
            "colors": ["navy", "charcoal", "white"],
            "style_desc": "Clean smart-casual essentials with athletic comfort.",
            "aesthetics": ["Smart Casual", "Streetwear", "Classic"],
            "brands": ["Uniqlo", "Nike", "Levi's"],
            "fabrics": ["cotton", "merino"],
            "fit": "tailored",
            "comfort": {"breathability": "high", "wrinkle_resistance": "high"},
            "budget": (200000, 750000),
            "items": [
                ("Crisp White Oxford", "top", "shirt", "white", "cotton", "Uniqlo", "L"),
                ("Navy Chino Trousers", "bottom", "chinos", "navy", "cotton", "Marks & Spencer", "32"),
                ("Charcoal Merino Crewneck", "top", "sweater", "charcoal", "wool", "Uniqlo", "L"),
                ("Black Running Sneakers", "footwear", "sneakers", "black", "mesh", "Nike", "42"),
                ("Raw Indigo Denim", "bottom", "jeans", "indigo", "denim", "Levi's", "32"),
                ("Olive Overshirt", "outerwear", "overshirt", "olive", "cotton", "Zara", "L"),
                ("Heather Grey Hoodie", "outerwear", "hoodie", "grey", "fleece", "Nike", "L"),
                ("Black Leather Derby", "footwear", "derby", "black", "leather", "Westside", "42"),
                ("Slate Polo Shirt", "top", "polo", "slate", "cotton", "H&M", "L"),
                ("Dark Navy Blazer", "outerwear", "blazer", "navy", "wool", "Marks & Spencer", "L"),
            ],
            "outfits": [
                ("Pitch Deck Day", "work", "Tailored navy blazer over crisp Oxford and chinos.", [0, 1, 9, 7], True),
                ("Coffee Walk", "casual", "Overshirt layered over grey fleece and sneakers.", [5, 6, 4, 3], True),
                ("Evening Dinner", "smart_casual", "Merino crewneck paired with dark chinos.", [2, 1, 7], False),
            ],
            "events": [
                ("Investor Demo Day", date(2026, 12, 15), "work", 0),
                ("Saturday Coffee Catchup", date(2026, 12, 19), "casual", 1),
                ("Team Dinner", date(2026, 12, 22), "smart_casual", 2),
            ],
            "wishlist_indices": [3, 4, 8],
        },
    ]

    users: list[User] = []
    for spec in demo_specs:
        user = _ensure_demo_user(db, counts, name=spec["name"], email=spec["email"])
        users.append(user)

        if db.scalars(select(StyleDNA).where(StyleDNA.user_id == user.id)).first() is None:
            db.add(
                StyleDNA(
                    user_id=user.id,
                    user_type=spec["user_type"],
                    preferred_colors=list(spec["colors"]),
                    style_description=spec["style_desc"],
                )
            )
            _bump(counts, "style_dna", "created")
        else:
            _bump(counts, "style_dna", "skipped")

        if db.scalars(select(Preference).where(Preference.user_id == user.id)).first() is None:
            db.add(
                Preference(
                    user_id=user.id,
                    preferred_fabrics=list(spec["fabrics"]),
                    preferred_fit=spec["fit"],
                    comfort_preferences=dict(spec["comfort"]),
                    budget_min=spec["budget"][0],
                    budget_max=spec["budget"][1],
                    currency="INR",
                )
            )
            _bump(counts, "preferences", "created")
        else:
            _bump(counts, "preferences", "skipped")

        for aes_name in spec["aesthetics"]:
            aes_id = aesthetics_by_name[aes_name].id
            exists = db.scalars(
                select(UserAesthetic).where(
                    UserAesthetic.user_id == user.id,
                    UserAesthetic.aesthetic_id == aes_id,
                )
            ).first()
            if exists is None:
                db.add(UserAesthetic(user_id=user.id, aesthetic_id=aes_id))
                _bump(counts, "user_aesthetics", "created")
            else:
                _bump(counts, "user_aesthetics", "skipped")

        for b_name in spec["brands"]:
            brand_id = brands_by_name[b_name].id
            exists = db.scalars(
                select(UserBrand).where(
                    UserBrand.user_id == user.id,
                    UserBrand.brand_id == brand_id,
                )
            ).first()
            if exists is None:
                db.add(UserBrand(user_id=user.id, brand_id=brand_id))
                _bump(counts, "user_brands", "created")
            else:
                _bump(counts, "user_brands", "skipped")

        user_items: list[ClothingItem] = []
        for item_name, cat, subcat, color, fabric, b_name, size in spec["items"]:
            existing_item = db.scalars(
                select(ClothingItem).where(
                    ClothingItem.user_id == user.id,
                    ClothingItem.name == item_name,
                )
            ).first()
            if existing_item is None:
                item = ClothingItem(
                    user_id=user.id,
                    name=item_name,
                    category=cat,
                    subcategory=subcat,
                    color=color,
                    fabric=fabric,
                    brand_id=brands_by_name[b_name].id,
                    size=size,
                    tags=[cat, color],
                    is_active=True,
                )
                db.add(item)
                db.flush()
                user_items.append(item)
                _bump(counts, "clothing_items", "created")
            else:
                user_items.append(existing_item)
                _bump(counts, "clothing_items", "skipped")

        user_outfits: list[Outfit] = []
        for outfit_name, occasion, reasoning, item_indices, is_saved in spec["outfits"]:
            existing_outfit = db.scalars(
                select(Outfit).where(
                    Outfit.user_id == user.id,
                    Outfit.name == outfit_name,
                )
            ).first()
            if existing_outfit is None:
                outfit = Outfit(
                    user_id=user.id,
                    name=outfit_name,
                    occasion=occasion,
                    ai_reasoning=reasoning,
                    is_saved=is_saved,
                )
                db.add(outfit)
                db.flush()
                _bump(counts, "outfits", "created")
            else:
                outfit = existing_outfit
                _bump(counts, "outfits", "skipped")
            user_outfits.append(outfit)

            for idx in item_indices:
                item_id = user_items[idx].id
                existing_oi = db.scalars(
                    select(OutfitItem).where(
                        OutfitItem.outfit_id == outfit.id,
                        OutfitItem.clothing_item_id == item_id,
                    )
                ).first()
                if existing_oi is None:
                    db.add(
                        OutfitItem(
                            outfit_id=outfit.id,
                            clothing_item_id=item_id,
                            user_id=user.id,
                        )
                    )
                    _bump(counts, "outfit_items", "created")
                else:
                    _bump(counts, "outfit_items", "skipped")

        for fb_idx, rating, comment in ((0, 5, "Great comfort and color harmony."), (1, 4, "Easy weekend silhouette.")):
            target_outfit = user_outfits[fb_idx]
            existing_fb = db.scalars(
                select(OutfitFeedback).where(
                    OutfitFeedback.user_id == user.id,
                    OutfitFeedback.outfit_id == target_outfit.id,
                )
            ).first()
            if existing_fb is None:
                db.add(
                    OutfitFeedback(
                        user_id=user.id,
                        outfit_id=target_outfit.id,
                        rating=rating,
                        comments=comment,
                    )
                )
                _bump(counts, "outfit_feedback", "created")
            else:
                _bump(counts, "outfit_feedback", "skipped")

        conv_title = f"{spec['name']} Capsule Wardrobe Chat"
        conv = db.scalars(
            select(Conversation).where(
                Conversation.user_id == user.id,
                Conversation.title == conv_title,
            )
        ).first()
        if conv is None:
            conv = Conversation(user_id=user.id, title=conv_title)
            db.add(conv)
            db.flush()
            _bump(counts, "conversations", "created")
        else:
            _bump(counts, "conversations", "skipped")

        demo_messages = [
            ("user", f"What should I pack for a 3-day trip matching my {spec['aesthetics'][0]} style?"),
            ("assistant", "Focus on two neutral bottoms and three breathable tops you can mix effortlessly."),
            ("user", "Can I pair linen trousers with loafers for work?"),
            ("assistant", "Yes, tailored linen trousers with structured loafers balance comfort and polish."),
        ]
        for role, content in demo_messages:
            existing_msg = db.scalars(
                select(Message).where(
                    Message.conversation_id == conv.id,
                    Message.role == role,
                    Message.content == content,
                )
            ).first()
            if existing_msg is None:
                db.add(Message(conversation_id=conv.id, role=role, content=content))
                _bump(counts, "messages", "created")
            else:
                _bump(counts, "messages", "skipped")

        for prod_idx in spec["wishlist_indices"]:
            prod = products[prod_idx]
            existing_wl = db.scalars(
                select(WishlistItem).where(
                    WishlistItem.user_id == user.id,
                    WishlistItem.product_id == prod.id,
                )
            ).first()
            if existing_wl is None:
                db.add(WishlistItem(user_id=user.id, product_id=prod.id))
                _bump(counts, "wishlist_items", "created")
            else:
                _bump(counts, "wishlist_items", "skipped")

        for ev_title, ev_date, ev_occasion, outfit_idx in spec["events"]:
            target_outfit = user_outfits[outfit_idx]
            existing_ev = db.scalars(
                select(CalendarEvent).where(
                    CalendarEvent.user_id == user.id,
                    CalendarEvent.title == ev_title,
                    CalendarEvent.event_date == ev_date,
                )
            ).first()
            if existing_ev is None:
                db.add(
                    CalendarEvent(
                        user_id=user.id,
                        outfit_id=target_outfit.id,
                        title=ev_title,
                        event_date=ev_date,
                        occasion=ev_occasion,
                        notes="Demo scheduled outfit.",
                    )
                )
                _bump(counts, "calendar_events", "created")
            else:
                _bump(counts, "calendar_events", "skipped")

        priv_title = f"{spec['name']} Personal Wardrobe Guide"
        priv_doc = db.scalars(
            select(KnowledgeDocument).where(
                KnowledgeDocument.user_id == user.id,
                KnowledgeDocument.title == priv_title,
            )
        ).first()
        if priv_doc is None:
            priv_doc = KnowledgeDocument(
                user_id=user.id,
                title=priv_title,
                source=f"user_notes/{user.id}/wardrobe.md",
                source_type="markdown",
                status="pending",
            )
            db.add(priv_doc)
            db.flush()
            _bump(counts, "knowledge_documents", "created")
        else:
            _bump(counts, "knowledge_documents", "skipped")

        priv_chunk = db.scalars(
            select(KnowledgeChunk).where(
                KnowledgeChunk.document_id == priv_doc.id,
                KnowledgeChunk.chunk_index == 0,
            )
        ).first()
        if priv_chunk is None:
            db.add(
                KnowledgeChunk(
                    document_id=priv_doc.id,
                    chunk_index=0,
                    vector_id=None,
                    index_namespace=user_namespace(user.id),
                    chunk_text=f"Private wardrobe preferences for {spec['name']}: prioritize {spec['fabrics'][0]}.",
                )
            )
            _bump(counts, "knowledge_chunks", "created")
        else:
            _bump(counts, "knowledge_chunks", "skipped")

    shared_docs_spec = [
        (
            "Seasonal Fabric Breathability Guide",
            "knowledge/fabric_guides.json",
            "Linen and lightweight combed cotton offer high airflow for humid climates.",
        ),
        (
            "Neutral Capsule Color Pairing",
            "knowledge/color_combinations.json",
            "Pair ivory, olive, and charcoal anchors with one muted accent tone.",
        ),
        (
            "Occasion Dress Code Foundations",
            "knowledge/occasion_guides.json",
            "Smart casual combines tailored trousers or dark denim with structured layering.",
        ),
    ]
    for title, source, chunk_text in shared_docs_spec:
        doc = db.scalars(
            select(KnowledgeDocument).where(
                KnowledgeDocument.user_id.is_(None),
                KnowledgeDocument.title == title,
            )
        ).first()
        if doc is None:
            doc = KnowledgeDocument(
                user_id=None,
                title=title,
                source=source,
                source_type="json",
                status="pending",
            )
            db.add(doc)
            db.flush()
            _bump(counts, "knowledge_documents", "created")
        else:
            _bump(counts, "knowledge_documents", "skipped")

        existing_chunk = db.scalars(
            select(KnowledgeChunk).where(
                KnowledgeChunk.document_id == doc.id,
                KnowledgeChunk.chunk_index == 0,
            )
        ).first()
        if existing_chunk is None:
            db.add(
                KnowledgeChunk(
                    document_id=doc.id,
                    chunk_index=0,
                    vector_id=None,
                    index_namespace=SHARED_NAMESPACE,
                    chunk_text=chunk_text,
                )
            )
            _bump(counts, "knowledge_chunks", "created")
        else:
            _bump(counts, "knowledge_chunks", "skipped")


def run_seed(
    *,
    demo: bool,
    session_factory: sessionmaker[Session] | None = None,
    app_env: str | None = None,
    is_local_sqlite: bool | None = None,
) -> tuple[int, dict[str, dict[str, int]]]:
    """Execute seeding inside a single transaction with environment safety checks."""
    effective_env = (app_env if app_env is not None else settings.app_env).strip().lower()
    counts: dict[str, dict[str, int]] = defaultdict(
        lambda: {"created": 0, "skipped": 0, "updated": 0}
    )

    if effective_env == "production":
        print("[ERROR] Refusing to seed database when APP_ENV=production.", file=sys.stderr)
        return 1, {}

    local_sqlite_ok = (
        is_local_sqlite
        if is_local_sqlite is not None
        else (settings.is_sqlite and not settings.is_memory_sqlite and settings.database_path is not None)
    )
    if demo and not local_sqlite_ok:
        print(
            "[ERROR] Refusing --demo seeding: target database is not an identified local SQLite file.",
            file=sys.stderr,
        )
        return 1, {}

    factory = session_factory or SessionLocal
    db = factory()
    try:
        with transaction_scope(db):
            catalog = seed_catalog(db, counts)
            if demo:
                seed_demo_data(db, catalog, counts)
    except Exception as exc:
        print(f"[ERROR] Seeding failed and rolled back: {exc}", file=sys.stderr)
        return 1, {}
    finally:
        db.close()

    return 0, {table: dict(stats) for table, stats in sorted(counts.items())}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Seed StyleSense SQLite3 database safely.")
    mode_group = parser.add_mutually_exclusive_group(required=True)
    mode_group.add_argument(
        "--catalog-only",
        action="store_true",
        help="Seed shared aesthetics, brands, and fictional catalog products only.",
    )
    mode_group.add_argument(
        "--demo",
        action="store_true",
        help="Seed catalog plus fictional inactive demonstration users and sample records.",
    )
    args = parser.parse_args(argv)

    exit_code, counts = run_seed(demo=bool(args.demo))
    if exit_code == 0:
        mode_label = "demo + catalog" if args.demo else "catalog-only"
        print(f"Seeding completed ({mode_label}):")
        for table, stats in counts.items():
            print(
                f"  - {table}: created={stats['created']}, "
                f"skipped={stats['skipped']}, updated={stats['updated']}"
            )
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
