"""Repository operations for fashion assistant conversations and messages."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.base import utc_now
from app.db.exceptions import InvalidDataError, RecordNotFoundError, normalize_pagination
from app.modules.assistant.models import Conversation, Message
from app.modules.auth.repository import require_user_by_id
from app.services.database_service import translate_integrity_error

VALID_MESSAGE_ROLES = frozenset({"user", "assistant"})


def create_conversation(
    db: Session,
    user_id: int,
    *,
    title: str | None = None,
) -> Conversation:
    """Create a new assistant conversation owned by ``user_id``."""
    require_user_by_id(db, user_id)
    conv = Conversation(
        user_id=user_id,
        title=title.strip() if title and title.strip() else None,
    )
    db.add(conv)
    db.flush()
    return conv


def get_conversation(
    db: Session,
    user_id: int,
    conversation_id: int,
) -> Conversation | None:
    """Retrieve a conversation owned by ``user_id``."""
    stmt = select(Conversation).where(
        Conversation.id == conversation_id,
        Conversation.user_id == user_id,
    )
    return db.scalars(stmt).first()


def require_conversation(
    db: Session,
    user_id: int,
    conversation_id: int,
) -> Conversation:
    """Retrieve an owned conversation or raise ``RecordNotFoundError``."""
    conv = get_conversation(db, user_id, conversation_id)
    if conv is None:
        raise RecordNotFoundError("Conversation not found.")
    return conv


def list_conversations(
    db: Session,
    user_id: int,
    *,
    limit: int = 20,
    offset: int = 0,
) -> list[Conversation]:
    """List conversations owned by ``user_id`` ordered most-recently updated first."""
    bounded_limit, bounded_offset = normalize_pagination(limit, offset)
    stmt = (
        select(Conversation)
        .where(Conversation.user_id == user_id)
        .order_by(Conversation.updated_at.desc(), Conversation.id.desc())
        .limit(bounded_limit)
        .offset(bounded_offset)
    )
    return list(db.scalars(stmt).all())


def update_conversation_title(
    db: Session,
    user_id: int,
    conversation_id: int,
    title: str | None,
) -> Conversation:
    """Update the title of an owned conversation."""
    conv = require_conversation(db, user_id, conversation_id)
    conv.title = title.strip() if title and title.strip() else None
    db.flush()
    return conv


def delete_conversation(
    db: Session,
    user_id: int,
    conversation_id: int,
) -> bool:
    """Delete an owned conversation and cascade to its messages."""
    conv = require_conversation(db, user_id, conversation_id)
    db.delete(conv)
    db.flush()
    return True


def add_message(
    db: Session,
    user_id: int,
    conversation_id: int,
    *,
    role: str,
    content: str,
    image_url: str | None = None,
) -> Message:
    """Append a message to an owned conversation."""
    conv = require_conversation(db, user_id, conversation_id)

    clean_role = role.strip().lower()
    if clean_role not in VALID_MESSAGE_ROLES:
        raise InvalidDataError("Message role must be 'user' or 'assistant'.")
    clean_content = content.strip()
    if not clean_content:
        raise InvalidDataError("Message content cannot be empty.")

    msg = Message(
        conversation_id=conv.id,
        role=clean_role,
        content=clean_content,
        image_url=image_url.strip() if image_url and image_url.strip() else None,
    )
    conv.updated_at = utc_now()
    db.add(msg)
    try:
        db.flush()
    except IntegrityError as exc:
        raise translate_integrity_error(exc) from exc
    return msg


def list_conversation_messages(
    db: Session,
    user_id: int,
    conversation_id: int,
    *,
    limit: int = 20,
    offset: int = 0,
) -> list[Message]:
    """Retrieve messages for an owned conversation in chronological order."""
    require_conversation(db, user_id, conversation_id)
    bounded_limit, bounded_offset = normalize_pagination(limit, offset)
    stmt = (
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.asc(), Message.id.asc())
        .limit(bounded_limit)
        .offset(bounded_offset)
    )
    return list(db.scalars(stmt).all())


def get_recent_conversation_messages(
    db: Session,
    user_id: int,
    conversation_id: int,
    *,
    limit: int = 20,
) -> list[Message]:
    """Retrieve the latest bounded messages in chronological order."""
    require_conversation(db, user_id, conversation_id)
    bounded_limit, _ = normalize_pagination(limit, 0)
    stmt = (
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.desc(), Message.id.desc())
        .limit(bounded_limit)
    )
    recent_desc = list(db.scalars(stmt).all())
    recent_desc.reverse()
    return recent_desc


def count_conversation_messages(
    db: Session,
    user_id: int,
    conversation_id: int,
) -> int:
    """Count messages inside an owned conversation."""
    require_conversation(db, user_id, conversation_id)
    stmt = select(func.count(Message.id)).where(Message.conversation_id == conversation_id)
    return int(db.scalar(stmt) or 0)
