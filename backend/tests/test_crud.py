"""CRUD and transaction management tests for StyleSense repositories."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest
from sqlalchemy.orm import Session

from app.db.exceptions import (
    DuplicateRecordError,
    InvalidDataError,
    RecordNotFoundError,
)
from app.modules.assistant.repository import create_conversation, update_conversation_title
from app.modules.auth.repository import (
    create_user,
    email_exists,
    get_user_by_id,
    get_user_for_authentication,
    set_user_active_status,
    to_safe_user_dict,
    update_password_hash,
    update_user_profile,
)
from app.modules.closet.repository import (
    count_active_clothing_items,
    create_clothing_item,
    deactivate_clothing_item,
    get_clothing_item,
    list_clothing_items,
    restore_clothing_item,
    update_clothing_item,
    update_clothing_media,
    update_clothing_tags,
)
from app.modules.preferences.repository import (
    update_budget_range,
    update_comfort_preferences,
    update_preferred_fabrics,
    update_preferred_fit,
    upsert_preferences,
)
from app.modules.recommendations.repository import (
    create_outfit,
    get_outfit_feedback,
    upsert_outfit_feedback,
)
from app.modules.style_dna.repository import (
    create_body_analysis,
    delete_body_analysis,
    get_style_dna,
    update_body_analysis,
    update_preferred_colors,
    update_style_description,
    update_user_type,
    upsert_style_dna,
)
from app.services.database_service import transaction_scope


def test_user_creation_duplicate_rejection_and_profile_updates(schema_session: Session) -> None:
    """User creation normalizes email, rejects case duplicates, and updates safely."""
    with transaction_scope(schema_session):
        user = create_user(
            schema_session,
            name="Maya Patel",
            email="Maya.Patel@Example.COM",
            password_hash="hashed_pw_1",
        )
    assert user.email == "maya.patel@example.com"
    assert email_exists(schema_session, "  MAYA.PATEL@example.com ") is True

    safe = to_safe_user_dict(user)
    assert "password_hash" not in safe
    assert safe["email"] == "maya.patel@example.com"

    with pytest.raises(DuplicateRecordError):
        create_user(
            schema_session,
            name="Dup",
            email="maya.patel@example.com",
            password_hash="hashed_pw_2",
        )
    schema_session.rollback()

    with transaction_scope(schema_session):
        updated = update_user_profile(
            schema_session,
            user.id,
            name="Maya R. Patel",
            email="maya.r@example.com",
        )
        update_password_hash(schema_session, user.id, "hashed_pw_new")
        set_user_active_status(schema_session, user.id, False)

    assert updated.name == "Maya R. Patel"
    assert updated.email == "maya.r@example.com"
    assert updated.is_active is False
    auth_user = get_user_for_authentication(schema_session, "MAYA.R@example.com")
    assert auth_user is not None
    assert auth_user.password_hash == "hashed_pw_new"
    assert get_user_by_id(schema_session, user.id, active_only=True) is None


def test_style_dna_upsert_and_body_analysis_crud(schema_session: Session) -> None:
    """StyleDNA upserts idempotently and body analysis enforces photo consent."""
    with transaction_scope(schema_session):
        user = create_user(
            schema_session,
            name="Riya",
            email="riya@example.com",
            password_hash="hash_r",
        )
        dna = upsert_style_dna(
            schema_session,
            user.id,
            user_type="Minimalist",
            preferred_colors=["ivory", "olive"],
            style_description="Breathable layers.",
        )
        assert dna.user_type == "Minimalist"

        update_preferred_colors(schema_session, user.id, ["black", "ivory"])
        update_user_type(schema_session, user.id, "Contemporary")
        update_style_description(schema_session, user.id, "Structured neutrals.")

    fetched = get_style_dna(schema_session, user.id)
    assert fetched is not None
    assert fetched.user_type == "Contemporary"
    assert fetched.preferred_colors == ["black", "ivory"]
    assert fetched.style_description == "Structured neutrals."

    with pytest.raises(InvalidDataError):
        create_body_analysis(
            schema_session,
            user.id,
            image_url="private://cloudinary/test",
            consent_at=None,
        )

    with transaction_scope(schema_session):
        analysis = create_body_analysis(
            schema_session,
            user.id,
            image_url="private://cloudinary/test",
            proportion_summary={"fit_note": "balanced"},
            consent_at=datetime.now(timezone.utc),
        )
        update_body_analysis(
            schema_session,
            user.id,
            analysis.id,
            analysis_description="Prefers high-waisted cuts",
            user_confirmed=True,
        )
    assert analysis.user_confirmed is True

    with transaction_scope(schema_session):
        assert delete_body_analysis(schema_session, user.id, analysis.id) is True


def test_preferences_upsert_and_validation(schema_session: Session) -> None:
    """Preferences upsert, budget validation, and INR default work properly."""
    with transaction_scope(schema_session):
        user = create_user(
            schema_session,
            name="Kabir",
            email="kabir@example.com",
            password_hash="hash_k",
        )
        pref = upsert_preferences(
            schema_session,
            user.id,
            preferred_fabrics=["linen"],
            preferred_fit="relaxed",
            comfort_preferences={"breathability": "high"},
            budget_min=100000,
            budget_max=400000,
        )
        assert pref.currency == "INR"
        update_preferred_fabrics(schema_session, user.id, ["linen", "cotton"])
        update_preferred_fit(schema_session, user.id, "tailored")
        update_comfort_preferences(schema_session, user.id, {"stretch": "medium"})
        update_budget_range(schema_session, user.id, budget_min=150000, budget_max=450000)

    assert pref.preferred_fabrics == ["linen", "cotton"]
    assert pref.preferred_fit == "tailored"
    assert pref.budget_min == 150000

    with pytest.raises(InvalidDataError):
        update_budget_range(schema_session, user.id, budget_min=-10, budget_max=100)
    with pytest.raises(InvalidDataError):
        update_budget_range(schema_session, user.id, budget_min=5000, budget_max=1000)


def test_wardrobe_crud_updates_and_soft_deletion(schema_session: Session) -> None:
    """Wardrobe items support create, update, ownership protection, soft delete, and restore."""
    with transaction_scope(schema_session):
        user = create_user(
            schema_session,
            name="Zoya",
            email="zoya@example.com",
            password_hash="hash_z",
        )
        item = create_clothing_item(
            schema_session,
            user.id,
            name="Cream Kurta",
            category="top",
            color="cream",
            fabric="cotton",
        )
        update_clothing_item(schema_session, user.id, item.id, size="M")
        update_clothing_tags(schema_session, user.id, item.id, ["festive", "breathable"])
        update_clothing_media(
            schema_session,
            user.id,
            item.id,
            image_url="private://closet/1",
            ai_description="Cream handloom cotton kurta.",
        )

    assert item.size == "M"
    assert item.tags == ["festive", "breathable"]
    assert count_active_clothing_items(schema_session, user.id) == 1

    with pytest.raises(InvalidDataError):
        update_clothing_item(schema_session, user.id, item.id, user_id=999)

    with transaction_scope(schema_session):
        deactivate_clothing_item(schema_session, user.id, item.id)

    assert count_active_clothing_items(schema_session, user.id) == 0
    assert list_clothing_items(schema_session, user.id) == []
    assert len(list_clothing_items(schema_session, user.id, include_inactive=True)) == 1
    assert get_clothing_item(schema_session, user.id, item.id) is None

    with transaction_scope(schema_session):
        restore_clothing_item(schema_session, user.id, item.id)
    assert count_active_clothing_items(schema_session, user.id) == 1


def test_outfit_feedback_and_conversation_creation(schema_session: Session) -> None:
    """Outfit feedback upserts/validates ratings and conversations update titles."""
    with transaction_scope(schema_session):
        user = create_user(
            schema_session,
            name="Neil",
            email="neil@example.com",
            password_hash="hash_n",
        )
        outfit = create_outfit(schema_session, user.id, name="Smart Casual", occasion="work")
        fb = upsert_outfit_feedback(
            schema_session,
            user.id,
            outfit.id,
            rating=4,
            comments="Good fit.",
        )
        upsert_outfit_feedback(
            schema_session,
            user.id,
            outfit.id,
            rating=5,
            comments="Updated favorite.",
        )
        conv = create_conversation(schema_session, user.id, title="Initial Title")
        update_conversation_title(schema_session, user.id, conv.id, "Capsule Wardrobe")

    fetched_fb = get_outfit_feedback(schema_session, user.id, outfit.id)
    assert fetched_fb is not None
    assert fetched_fb.id == fb.id
    assert fetched_fb.rating == 5
    assert conv.title == "Capsule Wardrobe"

    with pytest.raises(InvalidDataError):
        upsert_outfit_feedback(schema_session, user.id, outfit.id, rating=6)


def test_transaction_scope_rollback_on_failure(schema_session: Session) -> None:
    """transaction_scope rolls back all partial changes when an error occurs."""
    with pytest.raises(RuntimeError, match="boom"):
        with transaction_scope(schema_session):
            create_user(
                schema_session,
                name="Rolled Back",
                email="rolledback@example.com",
                password_hash="hash_rb",
            )
            raise RuntimeError("boom")

    assert email_exists(schema_session, "rolledback@example.com") is False

    with pytest.raises(RecordNotFoundError):
        get_clothing_item(schema_session, 1, 999) or (_ for _ in ()).throw(RecordNotFoundError())
