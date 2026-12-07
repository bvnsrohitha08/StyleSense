"""Tests for AI recommendation persistence, conversation history, and multimodal metadata."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.services.recommendation_persistence import (
    get_authorized_chat_history,
    persist_ai_outfit_recommendation,
    persist_assistant_reply,
    persist_user_message,
    save_clothing_multimodal_metadata,
    save_confirmed_body_analysis_metadata,
    start_assistant_conversation,
)
from app.db.exceptions import (
    DuplicateRecordError,
    InvalidDataError,
    OwnershipViolationError,
    RecordNotFoundError,
)
from app.modules.auth.repository import create_user
from app.modules.closet.repository import create_clothing_item, deactivate_clothing_item
from app.modules.recommendations.models import Outfit
from app.services.database_service import transaction_scope


def test_recommendation_persistence_validation_and_rollback(schema_session: Session) -> None:
    """Validates owned active clothing IDs and rolls back invalid recommendations."""
    with transaction_scope(schema_session):
        alice = create_user(
            schema_session,
            name="Alice Rec",
            email="alice_rec@example.com",
            password_hash="hash_a",
        )
        bob = create_user(
            schema_session,
            name="Bob Rec",
            email="bob_rec@example.com",
            password_hash="hash_b",
        )
        a_top = create_clothing_item(schema_session, alice.id, name="A Top", category="top")
        a_bottom = create_clothing_item(schema_session, alice.id, name="A Bottom", category="bottom")
        a_inactive = create_clothing_item(schema_session, alice.id, name="A Inactive", category="top")
        deactivate_clothing_item(schema_session, alice.id, a_inactive.id)
        b_top = create_clothing_item(schema_session, bob.id, name="B Top", category="top")

    # Empty clothing list rejected
    with pytest.raises(InvalidDataError):
        persist_ai_outfit_recommendation(
            schema_session,
            alice.id,
            name="Empty",
            clothing_item_ids=[],
            styling_explanation="Valid explanation.",
        )

    # Hallucinated clothing ID rejected
    with pytest.raises(OwnershipViolationError):
        persist_ai_outfit_recommendation(
            schema_session,
            alice.id,
            name="Hallucinated",
            clothing_item_ids=[a_top.id, 999999],
            styling_explanation="Valid explanation.",
        )

    # Cross-user clothing ID rejected
    with pytest.raises(OwnershipViolationError):
        persist_ai_outfit_recommendation(
            schema_session,
            alice.id,
            name="Cross User",
            clothing_item_ids=[a_top.id, b_top.id],
            styling_explanation="Valid explanation.",
        )

    # Inactive clothing ID rejected
    with pytest.raises(InvalidDataError):
        persist_ai_outfit_recommendation(
            schema_session,
            alice.id,
            name="Inactive",
            clothing_item_ids=[a_top.id, a_inactive.id],
            styling_explanation="Valid explanation.",
        )

    # Duplicate clothing ID rejected
    with pytest.raises(DuplicateRecordError):
        persist_ai_outfit_recommendation(
            schema_session,
            alice.id,
            name="Duplicate",
            clothing_item_ids=[a_top.id, a_top.id],
            styling_explanation="Valid explanation.",
        )

    # Zero partial outfits persisted after all invalid attempts
    assert schema_session.scalars(select(Outfit).where(Outfit.user_id == alice.id)).all() == []

    # Valid AI outfit persists atomically and leaves is_saved=False by default
    outfit = persist_ai_outfit_recommendation(
        schema_session,
        alice.id,
        name="Curated Work Look",
        occasion="work",
        clothing_item_ids=[a_top.id, a_bottom.id],
        styling_explanation="Clean balanced office silhouette.",
    )
    assert outfit.is_saved is False
    assert outfit.ai_reasoning == "Clean balanced office silhouette."
    assert len(outfit.outfit_items) == 2


def test_conversation_persistence_and_ownership(schema_session: Session) -> None:
    """Short-transaction chat helpers persist bounded history and isolate users."""
    with transaction_scope(schema_session):
        alice = create_user(
            schema_session,
            name="Alice Chat",
            email="alice_chat_ai@example.com",
            password_hash="hash_a",
        )
        bob = create_user(
            schema_session,
            name="Bob Chat",
            email="bob_chat_ai@example.com",
            password_hash="hash_b",
        )

    conv = start_assistant_conversation(schema_session, alice.id, title="AI Chat")
    persist_user_message(schema_session, alice.id, conv.id, content="Turn 1")
    persist_assistant_reply(schema_session, alice.id, conv.id, content="Reply 1")
    persist_user_message(schema_session, alice.id, conv.id, content="Turn 2")
    persist_assistant_reply(schema_session, alice.id, conv.id, content="Reply 2")

    history = get_authorized_chat_history(schema_session, alice.id, conv.id, limit=2)
    assert [h["content"] for h in history] == ["Turn 2", "Reply 2"]

    with pytest.raises(RecordNotFoundError):
        get_authorized_chat_history(schema_session, bob.id, conv.id)
    with pytest.raises(RecordNotFoundError):
        persist_assistant_reply(schema_session, bob.id, conv.id, content="Unauthorized")


def test_multimodal_metadata_and_consent_enforcement(schema_session: Session) -> None:
    """Clothing multimodal fields update cleanly and photo body analysis enforces consent."""
    with transaction_scope(schema_session):
        user = create_user(
            schema_session,
            name="MM User",
            email="mm_user@example.com",
            password_hash="hash_mm",
        )
        item = create_clothing_item(schema_session, user.id, name="Kurta", category="top")

    updated = save_clothing_multimodal_metadata(
        schema_session,
        user.id,
        item.id,
        image_url="private://cloudinary/closet/kurta-1",
        ai_description="Ivory handloom cotton kurta with mandarin collar.",
        tags=["ethnic", "breathable"],
    )
    assert updated.ai_description == "Ivory handloom cotton kurta with mandarin collar."
    assert updated.tags == ["ethnic", "breathable"]

    with pytest.raises(InvalidDataError):
        save_confirmed_body_analysis_metadata(
            schema_session,
            user.id,
            image_url="private://cloudinary/body/1",
            consent_at=None,
        )

    analysis = save_confirmed_body_analysis_metadata(
        schema_session,
        user.id,
        image_url="private://cloudinary/body/1",
        proportion_summary={"fit_preference": "structured_waist"},
        analysis_description="User confirmed structured tailoring preference.",
        user_confirmed=True,
        consent_at=datetime.now(timezone.utc),
    )
    assert analysis.user_confirmed is True
