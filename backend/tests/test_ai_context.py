"""Tests for AI context builder, wardrobe retrieval, shopping candidates, and privacy."""

from __future__ import annotations

from datetime import date, datetime, timezone, timedelta
import json

from sqlalchemy.orm import Session

from app.ai.services.context_builder import (
    build_ai_user_context,
    get_feedback_for_ai,
    get_shopping_candidates_for_ai,
    get_wardrobe_for_ai,
)
from app.modules.auth.repository import create_user
from app.modules.calendar.repository import create_calendar_event
from app.modules.closet.repository import create_clothing_item, deactivate_clothing_item
from app.modules.preferences.models import Brand
from app.modules.preferences.repository import add_user_brand, upsert_preferences
from app.modules.recommendations.repository import create_outfit, upsert_outfit_feedback
from app.modules.shopping.repository import upsert_product
from app.modules.style_dna.repository import create_body_analysis, upsert_style_dna
from app.services.database_service import transaction_scope


def test_ai_context_completeness_limits_and_privacy(schema_session: Session) -> None:
    """build_ai_user_context enforces limits, privacy exclusions, and JSON safety."""
    with transaction_scope(schema_session):
        alice = create_user(
            schema_session,
            name="Alice AI",
            email="alice_ctx_ai@example.com",
            password_hash="hashed_secret_alice",
        )
        bob = create_user(
            schema_session,
            name="Bob AI",
            email="bob_ctx_ai@example.com",
            password_hash="hashed_secret_bob",
        )
        upsert_style_dna(
            schema_session,
            alice.id,
            user_type="Minimalist",
            preferred_colors=["ivory", "olive"],
        )
        upsert_preferences(
            schema_session,
            alice.id,
            preferred_fabrics=["linen"],
            budget_min=100000,
            budget_max=300000,
        )
        # Unconfirmed and confirmed body analyses
        create_body_analysis(
            schema_session,
            alice.id,
            image_url="private://cloudinary/unconfirmed",
            proportion_summary={"note": "unconfirmed_secret"},
            user_confirmed=False,
            consent_at=datetime.now(timezone.utc),
        )
        create_body_analysis(
            schema_session,
            alice.id,
            image_url="private://cloudinary/confirmed",
            proportion_summary={"silhouette": "relaxed_shoulder"},
            analysis_description="Prefers relaxed tailoring.",
            user_confirmed=True,
            consent_at=datetime.now(timezone.utc),
        )

        created_items = []
        for idx in range(5):
            created_items.append(
                create_clothing_item(
                    schema_session,
                    alice.id,
                    name=f"Shirt {idx}",
                    category="top",
                    color="ivory",
                    fabric="linen",
                    tags=["work"],
                    image_url=f"private://cloudinary/item-{idx}",
                )
            )
        inactive = create_clothing_item(schema_session, alice.id, name="Inactive", category="top")
        deactivate_clothing_item(schema_session, alice.id, inactive.id)

        outfit = create_outfit(
            schema_session,
            alice.id,
            name="Work Outfit",
            occasion="work",
            is_saved=True,
            clothing_item_ids=[created_items[0].id],
        )
        upsert_outfit_feedback(schema_session, alice.id, outfit.id, rating=5, comments="Great!")
        create_calendar_event(
            schema_session,
            alice.id,
            outfit_id=outfit.id,
            title="Upcoming Meeting",
            event_date=date.today() + timedelta(days=2),
        )

        # Bob's private data
        create_clothing_item(schema_session, bob.id, name="Bob Private Coat", category="outerwear")

    ctx = build_ai_user_context(
        schema_session,
        alice.id,
        occasion="work",
        wardrobe_limit=2,
        include_calendar=True,
    )
    serialized = json.dumps(ctx)

    assert "hashed_secret_alice" not in serialized
    assert "alice_ctx_ai@example.com" not in serialized
    assert "private://cloudinary/" not in serialized
    assert "unconfirmed_secret" not in serialized
    assert "Bob" not in serialized
    assert "body_proportion_preferences" not in ctx

    assert ctx["request_context"] == {"occasion": "work"}
    assert ctx["wardrobe_summary"]["active_item_count"] == 5
    assert len(ctx["wardrobe_summary"]["items"]) == 2
    assert len(ctx["upcoming_calendar"]) == 1
    assert ctx["recent_feedback"][0]["occasion"] == "work"

    ctx_auth_body = build_ai_user_context(
        schema_session,
        alice.id,
        include_confirmed_body_preferences=True,
        authorized_for_body_analysis=True,
    )
    assert len(ctx_auth_body["body_proportion_preferences"]) == 1
    assert "unconfirmed_secret" not in json.dumps(ctx_auth_body)
    assert "private://cloudinary/" not in json.dumps(ctx_auth_body)


def test_ai_context_with_incomplete_profile_and_empty_wardrobe(schema_session: Session) -> None:
    """Incomplete profiles and empty wardrobes return valid JSON-serializable context."""
    with transaction_scope(schema_session):
        user = create_user(
            schema_session,
            name="New User",
            email="new_ai@example.com",
            password_hash="hash_new",
        )

    ctx = build_ai_user_context(schema_session, user.id, include_calendar=True)
    assert ctx["style_dna"] is None
    assert ctx["wardrobe_summary"]["active_item_count"] == 0
    assert ctx["wardrobe_summary"]["items"] == []
    assert ctx["upcoming_calendar"] == []
    assert json.dumps(ctx)


def test_wardrobe_and_shopping_retrieval_for_ai(schema_session: Session) -> None:
    """Wardrobe AI retrieval filters active items; shopping stays separate from closet."""
    with transaction_scope(schema_session):
        user = create_user(
            schema_session,
            name="Shopper",
            email="shopper_ai@example.com",
            password_hash="hash_sh",
        )
        brand = Brand(name="Uniqlo")
        schema_session.add(brand)
        schema_session.flush()

        add_user_brand(schema_session, user.id, brand.id)
        upsert_preferences(schema_session, user.id, budget_min=100000, budget_max=300000, currency="INR")

        create_clothing_item(
            schema_session,
            user.id,
            name="Closet Linen Shirt",
            category="top",
            subcategory="shirt",
            color="ivory",
            fabric="linen",
            brand_id=brand.id,
            tags=["summer", "casual"],
        )
        upsert_product(
            schema_session,
            name="Verified Retail Shirt",
            category="top",
            product_url="https://retailer.invalid/shirt-1",
            brand_id=brand.id,
            price=200000,
            currency="INR",
            source="verified_partner",
            last_verified_at=datetime.now(timezone.utc),
        )
        upsert_product(
            schema_session,
            name="Demo Fictional Shirt",
            category="top",
            product_url="https://example.com/products/demo-shirt",
            price=150000,
            currency="INR",
            source="demo_catalog",
        )

    wardrobe = get_wardrobe_for_ai(schema_session, user.id, subcategory="shirt", tags=["summer"])
    assert len(wardrobe) == 1
    assert wardrobe[0]["name"] == "Closet Linen Shirt"

    shopping_real = get_shopping_candidates_for_ai(schema_session, user.id, category="top")
    assert len(shopping_real) == 1
    assert shopping_real[0]["is_verified"] is True
    assert shopping_real[0]["is_demonstration"] is False

    shopping_with_demo = get_shopping_candidates_for_ai(
        schema_session, user.id, category="top", include_demo=True
    )
    assert len(shopping_with_demo) == 2
