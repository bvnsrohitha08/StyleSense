"""AI outfit persistence, short-transaction chat, and multimodal metadata helpers."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from app.db.exceptions import InvalidDataError
from app.modules.assistant.models import Conversation, Message
from app.modules.assistant.repository import (
    add_message,
    create_conversation,
    get_recent_conversation_messages,
)
from app.modules.closet.models import ClothingItem
from app.modules.closet.repository import update_clothing_item
from app.modules.recommendations.models import Outfit
from app.modules.recommendations.repository import create_outfit
from app.modules.style_dna.models import BodyAnalysis
from app.modules.style_dna.repository import create_body_analysis
from app.services.database_service import transaction_scope


def persist_ai_outfit_recommendation(
    db: Session,
    user_id: int,
    *,
    name: str,
    occasion: str | None = None,
    clothing_item_ids: list[int],
    styling_explanation: str,
    is_saved: bool = False,
    auto_commit: bool = True,
) -> Outfit:
    """Validate and atomically persist an AI-generated outfit recommendation.

    Rejects empty clothing lists, hallucinated IDs, inactive items, duplicate
    item IDs, and items belonging to another user. Stores only concise
    user-facing styling explanation in ``ai_reasoning``.
    """
    if not clothing_item_ids:
        raise InvalidDataError(
            "An outfit recommendation must reference at least one owned clothing item."
        )
    clean_explanation = styling_explanation.strip()
    if not clean_explanation:
        raise InvalidDataError("A user-facing styling explanation is required.")

    if auto_commit:
        with transaction_scope(db):
            outfit = create_outfit(
                db,
                user_id,
                name=name,
                occasion=occasion,
                ai_reasoning=clean_explanation,
                is_saved=is_saved,
                clothing_item_ids=clothing_item_ids,
            )
        return outfit

    return create_outfit(
        db,
        user_id,
        name=name,
        occasion=occasion,
        ai_reasoning=clean_explanation,
        is_saved=is_saved,
        clothing_item_ids=clothing_item_ids,
    )


def start_assistant_conversation(
    db: Session,
    user_id: int,
    *,
    title: str | None = None,
    auto_commit: bool = True,
) -> Conversation:
    """Create a fashion assistant conversation in a short transaction."""
    if auto_commit:
        with transaction_scope(db):
            return create_conversation(db, user_id, title=title)
    return create_conversation(db, user_id, title=title)


def persist_user_message(
    db: Session,
    user_id: int,
    conversation_id: int,
    *,
    content: str,
    image_url: str | None = None,
    auto_commit: bool = True,
) -> Message:
    """Persist a user chat message and release the SQLite lock before LLM calls."""
    if auto_commit:
        with transaction_scope(db):
            return add_message(
                db,
                user_id,
                conversation_id,
                role="user",
                content=content,
                image_url=image_url,
            )
    return add_message(
        db,
        user_id,
        conversation_id,
        role="user",
        content=content,
        image_url=image_url,
    )


def get_authorized_chat_history(
    db: Session,
    user_id: int,
    conversation_id: int,
    *,
    limit: int = 20,
) -> list[dict[str, Any]]:
    """Retrieve bounded chronological chat history for LLM prompt assembly."""
    messages = get_recent_conversation_messages(
        db,
        user_id,
        conversation_id,
        limit=limit,
    )
    return [
        {
            "id": msg.id,
            "role": msg.role,
            "content": msg.content,
            "image_url": msg.image_url,
            "created_at": msg.created_at.isoformat() if msg.created_at else None,
        }
        for msg in messages
    ]


def persist_assistant_reply(
    db: Session,
    user_id: int,
    conversation_id: int,
    *,
    content: str,
    auto_commit: bool = True,
) -> Message:
    """Persist an assistant reply in a separate short transaction after LLM return."""
    if auto_commit:
        with transaction_scope(db):
            return add_message(
                db,
                user_id,
                conversation_id,
                role="assistant",
                content=content,
                image_url=None,
            )
    return add_message(
        db,
        user_id,
        conversation_id,
        role="assistant",
        content=content,
        image_url=None,
    )


def save_clothing_multimodal_metadata(
    db: Session,
    user_id: int,
    item_id: int,
    *,
    image_url: str | None = None,
    ai_description: str | None = None,
    category: str | None = None,
    tags: list[str] | None = None,
    auto_commit: bool = True,
) -> ClothingItem:
    """Persist Cloudinary image references and AI-extracted clothing metadata."""
    updates: dict[str, Any] = {}
    if image_url is not None:
        updates["image_url"] = image_url
    if ai_description is not None:
        updates["ai_description"] = ai_description
    if category is not None:
        updates["category"] = category
    if tags is not None:
        updates["tags"] = tags

    if auto_commit:
        with transaction_scope(db):
            return update_clothing_item(db, user_id, item_id, **updates)
    return update_clothing_item(db, user_id, item_id, **updates)


def save_confirmed_body_analysis_metadata(
    db: Session,
    user_id: int,
    *,
    image_url: str | None = None,
    proportion_summary: dict[str, Any] | None = None,
    analysis_description: str | None = None,
    user_confirmed: bool = False,
    consent_at: datetime | None = None,
    auto_commit: bool = True,
) -> BodyAnalysis:
    """Persist optional body proportion analysis with strict photo-consent checks."""
    if auto_commit:
        with transaction_scope(db):
            return create_body_analysis(
                db,
                user_id,
                image_url=image_url,
                proportion_summary=proportion_summary,
                analysis_description=analysis_description,
                user_confirmed=user_confirmed,
                consent_at=consent_at,
            )
    return create_body_analysis(
        db,
        user_id,
        image_url=image_url,
        proportion_summary=proportion_summary,
        analysis_description=analysis_description,
        user_confirmed=user_confirmed,
        consent_at=consent_at,
    )
