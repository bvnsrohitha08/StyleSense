"""Unit tests for all 19 SQLAlchemy models and table-level constraints."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, configure_mappers

import app.db.model_registry as model_registry
from app.ai.rag.models import KnowledgeChunk, KnowledgeDocument
from app.db.base import Base
from app.modules.assistant.models import Conversation, Message
from app.modules.auth.models import User
from app.modules.closet.models import ClothingItem
from app.modules.preferences.models import Brand, Preference, UserBrand
from app.modules.recommendations.models import Outfit, OutfitFeedback
from app.modules.shopping.models import Product, WishlistItem
from app.modules.style_dna.models import Aesthetic, BodyAnalysis, StyleDNA, UserAesthetic

EXPECTED_TABLE_NAMES = {
    "users",
    "style_dna",
    "aesthetics",
    "user_aesthetics",
    "body_analyses",
    "brands",
    "user_brands",
    "preferences",
    "clothing_items",
    "outfits",
    "outfit_items",
    "outfit_feedback",
    "conversations",
    "messages",
    "products",
    "wishlist_items",
    "saved_shopping_concepts",
    "calendar_events",
    "knowledge_documents",
    "knowledge_chunks",
}


def _create_user(session: Session, email: str = "alice@example.com", name: str = "Alice") -> User:
    user = User(name=name, email=email, password_hash="hashed_secret_placeholder")
    session.add(user)
    session.flush()
    return user


def test_all_19_models_registered() -> None:
    """All 19 application tables are registered cleanly in Base.metadata."""
    configure_mappers()
    registered = set(Base.metadata.tables.keys())
    assert registered == EXPECTED_TABLE_NAMES
    assert len(registered) == 20
    assert len(model_registry.__all__) == 21  # Base + 20 models


def test_duplicate_user_emails_rejected_case_insensitive(schema_session: Session) -> None:
    """User emails are normalized and duplicate case variations are rejected."""
    u1 = User(name="Alice", email="  Alice@Example.COM ", password_hash="hash1")
    schema_session.add(u1)
    schema_session.commit()
    assert u1.email == "alice@example.com"

    u2 = User(name="Alice Two", email="ALICE@example.com", password_hash="hash2")
    schema_session.add(u2)
    with pytest.raises(IntegrityError):
        schema_session.commit()
    schema_session.rollback()

    with pytest.raises(IntegrityError):
        schema_session.execute(
            text(
                "INSERT INTO users (name, email, password_hash) "
                "VALUES ('Raw', 'AlIcE@ExAmPlE.cOm', 'hash3')"
            )
        )
        schema_session.commit()
    schema_session.rollback()


def test_one_style_dna_per_user(schema_session: Session) -> None:
    """At most one StyleDNA record is allowed per user."""
    user = _create_user(schema_session)
    schema_session.add(StyleDNA(user_id=user.id, preferred_colors=["black", "ivory"]))
    schema_session.commit()

    schema_session.add(StyleDNA(user_id=user.id, preferred_colors=["navy"]))
    with pytest.raises(IntegrityError):
        schema_session.commit()
    schema_session.rollback()


def test_one_preference_per_user(schema_session: Session) -> None:
    """At most one Preference record is allowed per user."""
    user = _create_user(schema_session)
    schema_session.add(Preference(user_id=user.id, preferred_fabrics=["cotton"]))
    schema_session.commit()

    schema_session.add(Preference(user_id=user.id, preferred_fabrics=["linen"]))
    with pytest.raises(IntegrityError):
        schema_session.commit()
    schema_session.rollback()


def test_duplicate_user_aesthetic_rejected(schema_session: Session) -> None:
    """Duplicate (user_id, aesthetic_id) associations are rejected."""
    user = _create_user(schema_session)
    aesthetic = Aesthetic(name="Minimalist")
    schema_session.add(aesthetic)
    schema_session.flush()

    schema_session.add(UserAesthetic(user_id=user.id, aesthetic_id=aesthetic.id))
    schema_session.commit()

    schema_session.add(UserAesthetic(user_id=user.id, aesthetic_id=aesthetic.id))
    with pytest.raises(IntegrityError):
        schema_session.commit()
    schema_session.rollback()


def test_duplicate_user_brand_rejected(schema_session: Session) -> None:
    """Duplicate (user_id, brand_id) associations are rejected."""
    user = _create_user(schema_session)
    brand = Brand(name="Fabindia")
    schema_session.add(brand)
    schema_session.flush()

    schema_session.add(UserBrand(user_id=user.id, brand_id=brand.id))
    schema_session.commit()

    schema_session.add(UserBrand(user_id=user.id, brand_id=brand.id))
    with pytest.raises(IntegrityError):
        schema_session.commit()
    schema_session.rollback()


def test_invalid_foreign_keys_rejected(schema_session: Session) -> None:
    """Foreign key constraints reject references to non-existent parent rows."""
    schema_session.add(
        ClothingItem(user_id=99999, name="Ghost Shirt", category="top")
    )
    with pytest.raises(IntegrityError):
        schema_session.commit()
    schema_session.rollback()


def test_negative_budgets_rejected(schema_session: Session) -> None:
    """Negative budget_min or budget_max values are rejected."""
    user1 = _create_user(schema_session, email="b1@example.com")
    schema_session.add(Preference(user_id=user1.id, budget_min=-100))
    with pytest.raises(IntegrityError):
        schema_session.commit()
    schema_session.rollback()

    user2 = _create_user(schema_session, email="b2@example.com")
    schema_session.add(Preference(user_id=user2.id, budget_max=-1))
    with pytest.raises(IntegrityError):
        schema_session.commit()
    schema_session.rollback()


def test_invalid_budget_ranges_rejected(schema_session: Session) -> None:
    """budget_max < budget_min is rejected; valid ranges succeed."""
    user = _create_user(schema_session, email="range@example.com")
    schema_session.add(Preference(user_id=user.id, budget_min=500000, budget_max=100000))
    with pytest.raises(IntegrityError):
        schema_session.commit()
    schema_session.rollback()

    user_ok = _create_user(schema_session, email="range_ok@example.com")
    pref = Preference(user_id=user_ok.id, budget_min=100000, budget_max=500000, currency="INR")
    schema_session.add(pref)
    schema_session.commit()
    assert pref.budget_max == 500000


def test_invalid_outfit_ratings_rejected(schema_session: Session) -> None:
    """Outfit ratings outside 1..5 are rejected."""
    user = _create_user(schema_session, email="rate@example.com")
    outfit = Outfit(user_id=user.id, name="Casual Friday")
    schema_session.add(outfit)
    schema_session.commit()

    for bad_rating in (0, 6):
        schema_session.add(
            OutfitFeedback(user_id=user.id, outfit_id=outfit.id, rating=bad_rating)
        )
        with pytest.raises(IntegrityError):
            schema_session.commit()
        schema_session.rollback()

    feedback = OutfitFeedback(user_id=user.id, outfit_id=outfit.id, rating=5)
    schema_session.add(feedback)
    schema_session.commit()
    assert feedback.rating == 5


def test_invalid_chat_roles_rejected(schema_session: Session) -> None:
    """Message role is restricted to 'user' or 'assistant'."""
    user = _create_user(schema_session, email="chat@example.com")
    conv = Conversation(user_id=user.id, title="Summer Styling")
    schema_session.add(conv)
    schema_session.commit()

    schema_session.add(Message(conversation_id=conv.id, role="system", content="invalid"))
    with pytest.raises(IntegrityError):
        schema_session.commit()
    schema_session.rollback()

    m1 = Message(conversation_id=conv.id, role="user", content="Suggest linen shirts")
    m2 = Message(conversation_id=conv.id, role="assistant", content="Try relaxed cream linen.")
    schema_session.add_all([m1, m2])
    schema_session.commit()
    assert len(conv.messages) == 2


def test_duplicate_wishlist_items_rejected(schema_session: Session) -> None:
    """Duplicate (user_id, product_id) entries in wishlist_items are rejected."""
    user = _create_user(schema_session, email="wish@example.com")
    product = Product(
        name="Linen Shirt",
        category="top",
        product_url="https://example.com/products/linen-shirt",
    )
    schema_session.add(product)
    schema_session.flush()

    schema_session.add(WishlistItem(user_id=user.id, product_id=product.id))
    schema_session.commit()

    schema_session.add(WishlistItem(user_id=user.id, product_id=product.id))
    with pytest.raises(IntegrityError):
        schema_session.commit()
    schema_session.rollback()


def test_negative_product_prices_rejected(schema_session: Session) -> None:
    """Negative product prices are rejected while NULL (unknown) prices succeed."""
    schema_session.add(
        Product(
            name="Bad Price",
            category="shoes",
            price=-500,
            product_url="https://example.com/products/bad-price",
        )
    )
    with pytest.raises(IntegrityError):
        schema_session.commit()
    schema_session.rollback()

    unknown_price = Product(
        name="Unknown Price",
        category="shoes",
        price=None,
        product_url="https://example.com/products/unknown-price",
    )
    schema_session.add(unknown_price)
    schema_session.commit()
    assert unknown_price.price is None


def test_duplicate_faiss_vector_id_within_namespace_rejected(schema_session: Session) -> None:
    """Duplicate (index_namespace, vector_id) pairs are rejected; NULL vector_ids allowed."""
    doc = KnowledgeDocument(user_id=None, title="Color Guide", status="indexed")
    schema_session.add(doc)
    schema_session.flush()

    c0 = KnowledgeChunk(
        document_id=doc.id,
        chunk_index=0,
        vector_id=None,
        index_namespace="shared",
        chunk_text="Pending chunk 0",
    )
    c1 = KnowledgeChunk(
        document_id=doc.id,
        chunk_index=1,
        vector_id=None,
        index_namespace="shared",
        chunk_text="Pending chunk 1",
    )
    c2 = KnowledgeChunk(
        document_id=doc.id,
        chunk_index=2,
        vector_id=42,
        index_namespace="shared",
        chunk_text="Indexed chunk 2",
    )
    schema_session.add_all([c0, c1, c2])
    schema_session.commit()

    schema_session.add(
        KnowledgeChunk(
            document_id=doc.id,
            chunk_index=3,
            vector_id=42,
            index_namespace="shared",
            chunk_text="Conflicting vector_id in same namespace",
        )
    )
    with pytest.raises(IntegrityError):
        schema_session.commit()
    schema_session.rollback()

    user = _create_user(schema_session, email="rag@example.com")
    priv_doc = KnowledgeDocument(user_id=user.id, title="User Notes", status="indexed")
    schema_session.add(priv_doc)
    schema_session.flush()
    priv_chunk = KnowledgeChunk(
        document_id=priv_doc.id,
        chunk_index=0,
        vector_id=42,
        index_namespace=f"user_{user.id}",
        chunk_text="Same vector_id allowed in distinct user namespace",
    )
    schema_session.add(priv_chunk)
    schema_session.commit()
    assert priv_chunk.vector_id == 42


def test_shared_and_private_knowledge_documents(schema_session: Session) -> None:
    """Shared (user_id=None) and private (user_id set) knowledge docs both work."""
    user = _create_user(schema_session, email="docs@example.com")
    shared_doc = KnowledgeDocument(user_id=None, title="Fabric Care", status="pending")
    private_doc = KnowledgeDocument(user_id=user.id, title="Personal Lookbook", status="processing")
    schema_session.add_all([shared_doc, private_doc])
    schema_session.commit()

    assert shared_doc.user_id is None
    assert private_doc.user_id == user.id


def test_photo_body_analysis_requires_consent(schema_session: Session) -> None:
    """Photo-based body analysis requires consent_at; text-only analysis does not."""
    user = _create_user(schema_session, email="body@example.com")
    schema_session.commit()
    schema_session.add(
        BodyAnalysis(
            user_id=user.id,
            image_url="private://cloudinary/body/1",
            consent_at=None,
        )
    )
    with pytest.raises(IntegrityError):
        schema_session.commit()
    schema_session.rollback()

    text_only = BodyAnalysis(
        user_id=user.id,
        image_url=None,
        analysis_description="Prefers high-waisted silhouettes",
        user_confirmed=True,
    )
    photo_consented = BodyAnalysis(
        user_id=user.id,
        image_url="private://cloudinary/body/1",
        consent_at=datetime.now(timezone.utc),
        user_confirmed=True,
    )
    schema_session.add_all([text_only, photo_consented])
    schema_session.commit()
    assert len(user.body_analyses) == 2


def test_transaction_rollback_on_constraint_violation(schema_session: Session) -> None:
    """Constraint violations roll back cleanly without leaving partial records."""
    _create_user(schema_session, email="valid_first@example.com")
    schema_session.commit()

    _create_user(schema_session, email="rollback_me@example.com")
    schema_session.add(
        Product(
            name="Invalid",
            category="top",
            price=-1,
            product_url="https://example.com/bad",
        )
    )
    with pytest.raises(IntegrityError):
        schema_session.commit()

    schema_session.rollback()
    count = schema_session.execute(
        text("SELECT COUNT(*) FROM users WHERE email = 'rollback_me@example.com'")
    ).scalar_one()
    assert count == 0
