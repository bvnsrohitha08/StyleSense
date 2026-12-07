"""Tests for ownership-safe foreign keys, cascades, and account deletion."""

from __future__ import annotations

from datetime import date, datetime, timezone

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.ai.rag.models import KnowledgeChunk, KnowledgeDocument
from app.modules.assistant.models import Conversation, Message
from app.modules.auth.models import User
from app.modules.calendar.models import CalendarEvent
from app.modules.closet.models import ClothingItem
from app.modules.preferences.models import Brand, Preference, UserBrand
from app.modules.recommendations.models import Outfit, OutfitFeedback, OutfitItem
from app.modules.shopping.models import Product, WishlistItem
from app.modules.style_dna.models import Aesthetic, BodyAnalysis, StyleDNA, UserAesthetic


def _seed_user_bundle(session: Session, suffix: str) -> dict[str, object]:
    user = User(
        name=f"User {suffix}",
        email=f"user_{suffix}@example.com",
        password_hash="hashed_pw",
    )
    session.add(user)
    session.flush()

    item = ClothingItem(user_id=user.id, name=f"Kurta {suffix}", category="top")
    outfit = Outfit(user_id=user.id, name=f"Festive {suffix}", occasion="festive", is_saved=True)
    session.add_all([item, outfit])
    session.flush()

    outfit_item = OutfitItem(outfit_id=outfit.id, clothing_item_id=item.id, user_id=user.id)
    feedback = OutfitFeedback(user_id=user.id, outfit_id=outfit.id, rating=5)
    event = CalendarEvent(
        user_id=user.id,
        outfit_id=outfit.id,
        title=f"Event {suffix}",
        event_date=date(2026, 12, 10),
    )
    conv = Conversation(user_id=user.id, title=f"Chat {suffix}")
    session.add_all([outfit_item, feedback, event, conv])
    session.flush()

    msg = Message(conversation_id=conv.id, role="user", content="Hello stylist")
    style_dna = StyleDNA(user_id=user.id, preferred_colors=["emerald"])
    pref = Preference(user_id=user.id, preferred_fabrics=["cotton"])
    body = BodyAnalysis(
        user_id=user.id,
        image_url=f"private://body/{suffix}",
        consent_at=datetime.now(timezone.utc),
    )
    doc = KnowledgeDocument(user_id=user.id, title=f"Doc {suffix}", status="indexed")
    session.add_all([msg, style_dna, pref, body, doc])
    session.flush()

    chunk = KnowledgeChunk(
        document_id=doc.id,
        chunk_index=0,
        vector_id=1,
        index_namespace=f"user_{user.id}",
        chunk_text="Private styling tip",
    )
    session.add(chunk)
    session.commit()

    return {
        "user": user,
        "item": item,
        "outfit": outfit,
        "conv": conv,
        "doc": doc,
    }


def test_duplicate_outfit_items_rejected(schema_session: Session) -> None:
    """The same clothing item cannot be added twice to the same outfit."""
    bundle = _seed_user_bundle(schema_session, "dup_oi")
    user: User = bundle["user"]  # type: ignore[assignment]
    item: ClothingItem = bundle["item"]  # type: ignore[assignment]
    outfit: Outfit = bundle["outfit"]  # type: ignore[assignment]

    schema_session.add(
        OutfitItem(outfit_id=outfit.id, clothing_item_id=item.id, user_id=user.id)
    )
    with pytest.raises(IntegrityError):
        schema_session.commit()
    schema_session.rollback()


def test_cross_user_outfit_items_rejected(schema_session: Session) -> None:
    """User A's outfit cannot include User B's clothing item."""
    bundle_a = _seed_user_bundle(schema_session, "a1")
    bundle_b = _seed_user_bundle(schema_session, "b1")
    user_a: User = bundle_a["user"]  # type: ignore[assignment]
    outfit_a: Outfit = bundle_a["outfit"]  # type: ignore[assignment]
    item_b: ClothingItem = bundle_b["item"]  # type: ignore[assignment]

    schema_session.add(
        OutfitItem(outfit_id=outfit_a.id, clothing_item_id=item_b.id, user_id=user_a.id)
    )
    with pytest.raises(IntegrityError):
        schema_session.commit()
    schema_session.rollback()


def test_cross_user_outfit_feedback_rejected(schema_session: Session) -> None:
    """User A cannot submit feedback on User B's outfit."""
    bundle_a = _seed_user_bundle(schema_session, "a2")
    bundle_b = _seed_user_bundle(schema_session, "b2")
    user_a: User = bundle_a["user"]  # type: ignore[assignment]
    outfit_b: Outfit = bundle_b["outfit"]  # type: ignore[assignment]

    schema_session.add(
        OutfitFeedback(user_id=user_a.id, outfit_id=outfit_b.id, rating=4)
    )
    with pytest.raises(IntegrityError):
        schema_session.commit()
    schema_session.rollback()


def test_cross_user_calendar_outfit_rejected(schema_session: Session) -> None:
    """User A cannot schedule User B's outfit on their calendar."""
    bundle_a = _seed_user_bundle(schema_session, "a3")
    bundle_b = _seed_user_bundle(schema_session, "b3")
    user_a: User = bundle_a["user"]  # type: ignore[assignment]
    outfit_b: Outfit = bundle_b["outfit"]  # type: ignore[assignment]

    schema_session.add(
        CalendarEvent(
            user_id=user_a.id,
            outfit_id=outfit_b.id,
            title="Unauthorized Event",
            event_date=date(2026, 12, 11),
        )
    )
    with pytest.raises(IntegrityError):
        schema_session.commit()
    schema_session.rollback()


def test_referenced_clothing_item_restricts_hard_delete_and_allows_soft_delete(
    schema_session: Session,
) -> None:
    """Hard-deleting a clothing item used in an outfit is restricted; soft-delete works."""
    bundle = _seed_user_bundle(schema_session, "restrict")
    item: ClothingItem = bundle["item"]  # type: ignore[assignment]

    schema_session.delete(item)
    with pytest.raises(IntegrityError):
        schema_session.commit()
    schema_session.rollback()

    refreshed_item = schema_session.get(ClothingItem, item.id)
    assert refreshed_item is not None
    refreshed_item.is_active = False
    schema_session.commit()
    assert refreshed_item.is_active is False


def test_brand_deletion_sets_null_on_items_and_products(schema_session: Session) -> None:
    """Deleting a shared Brand sets brand_id to NULL on clothing items and products."""
    user = User(name="BrandUser", email="brand_user@example.com", password_hash="hash")
    brand = Brand(name="Zara")
    schema_session.add_all([user, brand])
    schema_session.flush()

    item = ClothingItem(user_id=user.id, name="Blazer", category="outerwear", brand_id=brand.id)
    product = Product(
        brand_id=brand.id,
        name="Wool Blazer",
        category="outerwear",
        product_url="https://example.com/zara-blazer",
    )
    schema_session.add_all([item, product])
    schema_session.commit()

    schema_session.delete(brand)
    schema_session.commit()

    schema_session.expire_all()
    assert schema_session.get(ClothingItem, item.id).brand_id is None  # type: ignore[union-attr]
    assert schema_session.get(Product, product.id).brand_id is None  # type: ignore[union-attr]


def test_account_deletion_cascades_safely_and_preserves_others_and_catalogs(
    schema_session: Session,
) -> None:
    """Deleting User A removes only User A's records and keeps User B & shared catalogs."""
    aesthetic = Aesthetic(name="Old Money")
    brand = Brand(name="Andamen")
    product = Product(
        name="Oxford Shirt",
        category="top",
        product_url="https://example.com/andamen-oxford",
    )
    shared_doc = KnowledgeDocument(user_id=None, title="Shared Styling Guide", status="indexed")
    schema_session.add_all([aesthetic, brand, product, shared_doc])
    schema_session.flush()

    shared_chunk = KnowledgeChunk(
        document_id=shared_doc.id,
        chunk_index=0,
        vector_id=10,
        index_namespace="shared",
        chunk_text="Shared fashion guideline",
    )
    schema_session.add(shared_chunk)
    schema_session.commit()

    bundle_a = _seed_user_bundle(schema_session, "del_a")
    bundle_b = _seed_user_bundle(schema_session, "del_b")
    user_a: User = bundle_a["user"]  # type: ignore[assignment]
    user_b: User = bundle_b["user"]  # type: ignore[assignment]

    schema_session.add_all(
        [
            UserAesthetic(user_id=user_a.id, aesthetic_id=aesthetic.id),
            UserBrand(user_id=user_a.id, brand_id=brand.id),
            WishlistItem(user_id=user_a.id, product_id=product.id),
            UserAesthetic(user_id=user_b.id, aesthetic_id=aesthetic.id),
        ]
    )
    schema_session.commit()

    user_a_id = user_a.id
    user_b_id = user_b.id

    schema_session.delete(user_a)
    schema_session.commit()

    assert schema_session.get(User, user_a_id) is None
    for table_name in (
        "style_dna",
        "user_aesthetics",
        "body_analyses",
        "user_brands",
        "preferences",
        "clothing_items",
        "outfits",
        "outfit_items",
        "outfit_feedback",
        "conversations",
        "wishlist_items",
        "calendar_events",
        "knowledge_documents",
    ):
        remaining_a = schema_session.execute(
            text(f"SELECT COUNT(*) FROM {table_name} WHERE user_id = :uid"),
            {"uid": user_a_id},
        ).scalar_one()
        assert remaining_a == 0, f"Expected 0 rows for deleted user in {table_name}"

    assert schema_session.get(User, user_b_id) is not None
    assert (
        schema_session.execute(
            text("SELECT COUNT(*) FROM outfits WHERE user_id = :uid"),
            {"uid": user_b_id},
        ).scalar_one()
        == 1
    )
    assert schema_session.get(Aesthetic, aesthetic.id) is not None
    assert schema_session.get(Brand, brand.id) is not None
    assert schema_session.get(Product, product.id) is not None
    assert schema_session.get(KnowledgeDocument, shared_doc.id) is not None
    assert schema_session.get(KnowledgeChunk, shared_chunk.id) is not None
