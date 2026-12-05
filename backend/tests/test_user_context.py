"""Tests for user_context_service privacy, completeness, and empty-profile safety."""

from __future__ import annotations

from datetime import datetime, timezone
import json

from sqlalchemy.orm import Session

from app.modules.auth.repository import create_user
from app.modules.closet.repository import create_clothing_item, deactivate_clothing_item
from app.modules.preferences.models import Brand
from app.modules.preferences.repository import add_user_brand, upsert_preferences
from app.modules.recommendations.repository import create_outfit, upsert_outfit_feedback
from app.modules.style_dna.models import Aesthetic
from app.modules.style_dna.repository import (
    add_user_aesthetic,
    create_body_analysis,
    upsert_style_dna,
)
from app.services.database_service import transaction_scope
from app.services.user_context_service import get_user_context


def test_user_context_completeness_and_privacy(schema_session: Session) -> None:
    """get_user_context returns complete JSON-serializable data without sensitive fields."""
    with transaction_scope(schema_session):
        alice = create_user(
            schema_session,
            name="Alice Context",
            email="alice_ctx@example.com",
            password_hash="super_secret_hash_alice",
        )
        bob = create_user(
            schema_session,
            name="Bob Other",
            email="bob_ctx@example.com",
            password_hash="super_secret_hash_bob",
        )
        aes = Aesthetic(name="Minimalist")
        brand = Brand(name="Uniqlo")
        schema_session.add_all([aes, brand])
        schema_session.flush()

        upsert_style_dna(
            schema_session,
            alice.id,
            user_type="Minimalist",
            preferred_colors=["ivory", "olive"],
            style_description="Breathable layers.",
        )
        add_user_aesthetic(schema_session, alice.id, aes.id)
        add_user_brand(schema_session, alice.id, brand.id)
        upsert_preferences(
            schema_session,
            alice.id,
            preferred_fabrics=["linen"],
            preferred_fit="relaxed",
            comfort_preferences={"breathability": "high"},
            budget_min=100000,
            budget_max=300000,
            currency="INR",
        )
        create_body_analysis(
            schema_session,
            alice.id,
            image_url="private://cloudinary/alice-body-photo",
            proportion_summary={"shoulder_line": "balanced"},
            analysis_description="Confirmed fit note",
            user_confirmed=True,
            consent_at=datetime.now(timezone.utc),
        )
        top = create_clothing_item(
            schema_session,
            alice.id,
            name="Alice Linen Shirt",
            category="top",
            color="ivory",
            fabric="linen",
            brand_id=brand.id,
            image_url="private://cloudinary/alice-shirt",
        )
        inactive_item = create_clothing_item(
            schema_session,
            alice.id,
            name="Alice Retired Shirt",
            category="top",
        )
        deactivate_clothing_item(schema_session, alice.id, inactive_item.id)
        outfit = create_outfit(
            schema_session,
            alice.id,
            name="Alice Work Look",
            occasion="work",
            ai_reasoning="Clean neutral office outfit.",
            is_saved=True,
            clothing_item_ids=[top.id],
        )
        upsert_outfit_feedback(
            schema_session,
            alice.id,
            outfit.id,
            rating=5,
            comments="Loved the fit.",
        )

        # Bob's private data must never bleed into Alice's context
        create_clothing_item(
            schema_session,
            bob.id,
            name="Bob Secret Jacket",
            category="outerwear",
        )
        create_outfit(
            schema_session,
            bob.id,
            name="Bob Saved Outfit",
            is_saved=True,
        )

    ctx = get_user_context(schema_session, alice.id)
    serialized = json.dumps(ctx)

    assert "super_secret_hash_alice" not in serialized
    assert "super_secret_hash_bob" not in serialized
    assert "private://cloudinary/" not in serialized
    assert "Bob" not in serialized
    assert "Alice Retired Shirt" not in serialized
    assert "body_proportion_preferences" not in ctx

    assert ctx["user"]["name"] == "Alice Context"
    assert ctx["style_dna"]["user_type"] == "Minimalist"
    assert ctx["selected_aesthetics"][0]["name"] == "Minimalist"
    assert ctx["preferred_colors"] == ["ivory", "olive"]
    assert ctx["preferred_brands"][0]["name"] == "Uniqlo"
    assert ctx["preferences"]["budget_max"] == 300000
    assert ctx["wardrobe_summary"]["active_item_count"] == 1
    assert ctx["wardrobe_summary"]["categories"] == {"top": 1}
    assert len(ctx["saved_outfits"]) == 1
    assert ctx["recent_feedback"][0]["rating"] == 5

    # Explicit + authorized body proportion inclusion still omits private image URLs
    ctx_with_body = get_user_context(
        schema_session,
        alice.id,
        include_confirmed_body_preferences=True,
        authorized_for_body_analysis=True,
    )
    assert len(ctx_with_body["body_proportion_preferences"]) == 1
    assert "private://cloudinary/" not in json.dumps(ctx_with_body)


def test_user_context_with_incomplete_profile_and_empty_wardrobe(schema_session: Session) -> None:
    """Users with no StyleDNA, preferences, wardrobe, or outfits still receive valid context."""
    with transaction_scope(schema_session):
        user = create_user(
            schema_session,
            name="Fresh User",
            email="fresh@example.com",
            password_hash="hash_fresh",
        )

    ctx = get_user_context(schema_session, user.id)
    assert ctx["style_dna"] is None
    assert ctx["selected_aesthetics"] == []
    assert ctx["preferred_colors"] == []
    assert ctx["preferred_brands"] == []
    assert ctx["preferences"]["currency"] == "INR"
    assert ctx["wardrobe_summary"]["active_item_count"] == 0
    assert ctx["wardrobe_summary"]["items"] == []
    assert ctx["saved_outfits"] == []
    assert ctx["recent_feedback"] == []
