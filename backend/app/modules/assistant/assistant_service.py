"""RAG retrieval, standalone AI service adapter orchestration, and conversation management."""

from __future__ import annotations

from dataclasses import dataclass, field
import logging
import re
from typing import Any

from fastapi import status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.ai.rag.contracts import is_faiss_available
from app.ai.rag.models import KnowledgeChunk, KnowledgeDocument
from app.ai.services.context_builder import build_ai_user_context, get_wardrobe_for_ai
from app.ai.services.recommendation_persistence import (
    get_authorized_chat_history,
    persist_assistant_reply,
    persist_user_message,
    start_assistant_conversation,
)
from app.db.exceptions import escape_like
from app.modules.assistant.models import Conversation, Message
from app.modules.assistant.repository import (
    delete_conversation,
    get_recent_conversation_messages,
    list_conversation_messages,
    list_conversations,
    require_conversation,
    update_conversation_title,
)
from app.modules.recommendations.repository import list_outfits
from app.services.ai_client_service import (
    AIProviderInvocationError,
    AIProviderNotConfiguredError,
    AIProviderTimeoutError,
    AIServiceClientProtocol,
    KnowledgeSourceItem,
    get_ai_service_client,
)
from app.services.database_service import transaction_scope
from app.services.image_storage_service import authorize_user_image_reference
from app.utils.api_error import APIError

logger = logging.getLogger(__name__)

_STOPWORDS = frozenset(
    {
        "a", "an", "and", "are", "can", "do", "for", "from", "how", "i", "in", "is",
        "it", "me", "my", "of", "on", "or", "should", "suggest", "the", "to", "wear",
        "what", "which", "with", "you", "your", "outfit", "outfits", "style", "match",
        "existing", "wardrobe", "closet",
    }
)

_KNOWN_OCCASIONS = {
    "presentation": "formal",
    "college": "smart-casual",
    "interview": "formal",
    "office": "office",
    "work": "work",
    "formal": "formal",
    "casual": "casual",
    "party": "party",
    "date": "date",
    "wedding": "formal",
    "gym": "gym",
    "workout": "gym",
    "travel": "casual",
}

_KNOWN_SEASONS = {"summer", "winter", "spring", "autumn", "fall", "monsoon", "rainy"}


@dataclass(frozen=True, slots=True)
class RetrievedAssistantContext:
    """Structured user-scoped context retrieved for one assistant turn."""

    occasion: str | None
    season: str | None
    keywords: list[str]
    user_context: dict[str, Any]
    matched_wardrobe_items: list[dict[str, Any]]
    relevant_outfits: list[dict[str, Any]]
    knowledge_snippets: list[dict[str, Any]]
    history_messages: list[dict[str, Any]]


@dataclass(frozen=True, slots=True)
class AssistantTurnResult:
    """Complete persisted messages and generation metadata for a chat turn."""

    conversation_id: int
    user_message: Message
    assistant_message: Message
    response_source: str
    ai_provider_configured: bool
    provider: str | None
    model: str | None
    provider_status: str
    configuration_note: str | None
    retrieved: RetrievedAssistantContext
    sources: list[KnowledgeSourceItem] = field(default_factory=list)


def _extract_query_signals(question: str) -> tuple[str | None, str | None, list[str]]:
    tokens = re.findall(r"[a-z0-9-]+", question.lower())
    detected_occasion: str | None = None
    detected_season: str | None = None
    for token in tokens:
        if detected_occasion is None and token in _KNOWN_OCCASIONS:
            detected_occasion = token
        if detected_season is None and token in _KNOWN_SEASONS:
            detected_season = token
    keywords = [tok for tok in dict.fromkeys(tokens) if len(tok) >= 3 and tok not in _STOPWORDS]
    return detected_occasion, detected_season, keywords[:8]


def _score_wardrobe_item(
    item: dict[str, Any],
    *,
    keywords: list[str],
    occasion: str | None,
    season: str | None,
    preferred_colors: set[str],
) -> float:
    blob = " ".join(
        [
            str(item.get("name") or ""),
            str(item.get("category") or ""),
            str(item.get("subcategory") or ""),
            str(item.get("color") or ""),
            str(item.get("fabric") or ""),
            str(item.get("ai_description") or ""),
            " ".join(str(t) for t in (item.get("tags") or [])),
        ]
    ).lower()
    item_tokens = set(re.findall(r"[a-z0-9-]+", blob))
    score = 0.0
    for kw in keywords:
        if kw in item_tokens or kw in blob:
            score += 3.0
    if occasion:
        mapped = _KNOWN_OCCASIONS.get(occasion, occasion)
        if occasion in item_tokens or mapped in item_tokens:
            score += 2.5
    if season and season in item_tokens:
        score += 2.0
    item_color = str(item.get("color") or "").strip().lower()
    if item_color and item_color in preferred_colors:
        score += 1.0
    return score


def _retrieve_authorized_knowledge_snippets(
    db: Session,
    *,
    user_id: int,
    keywords: list[str],
    limit: int = 3,
) -> list[dict[str, Any]]:
    """Retrieve authorized indexed private/shared knowledge chunks from SQLite."""
    if not keywords or is_faiss_available():
        return []

    filters = [
        KnowledgeChunk.chunk_text.ilike(f"%{escape_like(kw)}%", escape="\\")
        for kw in keywords[:5]
    ]
    stmt = (
        select(KnowledgeChunk)
        .options(joinedload(KnowledgeChunk.document))
        .join(KnowledgeDocument, KnowledgeDocument.id == KnowledgeChunk.document_id)
        .where(
            KnowledgeDocument.status == "indexed",
            or_(
                KnowledgeDocument.user_id.is_(None),
                KnowledgeDocument.user_id == user_id,
            ),
            or_(*filters),
        )
        .order_by(KnowledgeChunk.id.asc())
        .limit(limit)
    )
    chunks = list(db.scalars(stmt).all())
    return [
        {
            "document_title": chunk.document.title if chunk.document else "Knowledge Note",
            "chunk_index": chunk.chunk_index,
            "text": chunk.chunk_text,
            "is_shared": (chunk.document.user_id is None) if chunk.document else True,
        }
        for chunk in chunks
    ]


def retrieve_relevant_context(
    db: Session,
    user_id: int,
    conversation_id: int,
    question: str,
) -> RetrievedAssistantContext:
    """Retrieve query-relevant, strictly user-scoped StyleSense context."""
    occasion, season, keywords = _extract_query_signals(question)
    mapped_occasion = _KNOWN_OCCASIONS.get(occasion, occasion) if occasion else None

    user_context = build_ai_user_context(
        db,
        user_id,
        occasion=mapped_occasion,
        wardrobe_limit=50,
        outfit_limit=10,
        feedback_limit=10,
        include_confirmed_body_preferences=True,
        authorized_for_body_analysis=True,
    )

    preferred_colors = {
        str(c).strip().lower()
        for c in (user_context.get("preferred_colors") or [])
        if str(c).strip()
    }

    wardrobe_candidates = get_wardrobe_for_ai(db, user_id, limit=50, offset=0)
    scored_items = [
        (
            _score_wardrobe_item(
                item,
                keywords=keywords,
                occasion=occasion,
                season=season,
                preferred_colors=preferred_colors,
            ),
            item,
        )
        for item in wardrobe_candidates
    ]
    scored_items.sort(key=lambda pair: (-pair[0], pair[1]["id"]))
    relevant_items = [item for score, item in scored_items if score > 0][:10]
    if not relevant_items and wardrobe_candidates:
        relevant_items = wardrobe_candidates[:8]

    outfits = list_outfits(db, user_id, limit=10, offset=0)
    relevant_outfits: list[dict[str, Any]] = []
    for outfit in outfits:
        outfit_occ = (outfit.occasion or "").strip().lower()
        if mapped_occasion and outfit_occ and mapped_occasion not in outfit_occ and occasion not in outfit_occ:
            continue
        relevant_outfits.append(
            {
                "id": outfit.id,
                "name": outfit.name,
                "occasion": outfit.occasion,
                "is_saved": outfit.is_saved,
                "reasoning": outfit.ai_reasoning,
                "items": [
                    {
                        "id": oi.clothing_item.id,
                        "name": oi.clothing_item.name,
                        "category": oi.clothing_item.category,
                        "color": oi.clothing_item.color,
                    }
                    for oi in outfit.outfit_items
                    if oi.clothing_item is not None
                ],
            }
        )
        if len(relevant_outfits) >= 5:
            break

    knowledge_snippets = _retrieve_authorized_knowledge_snippets(
        db,
        user_id=user_id,
        keywords=keywords,
        limit=3,
    )
    history = get_authorized_chat_history(db, user_id, conversation_id, limit=20)

    return RetrievedAssistantContext(
        occasion=occasion,
        season=season,
        keywords=keywords,
        user_context=user_context,
        matched_wardrobe_items=relevant_items,
        relevant_outfits=relevant_outfits,
        knowledge_snippets=knowledge_snippets,
        history_messages=history,
    )


def _build_ai_service_user_context(retrieved: RetrievedAssistantContext) -> dict[str, Any]:
    """Build strictly sanitized, bounded context for the external AI service."""
    ctx = retrieved.user_context
    safe_items = [
        {
            "id": item.get("id"),
            "name": item.get("name"),
            "category": item.get("category"),
            "subcategory": item.get("subcategory"),
            "color": item.get("color"),
            "fabric": item.get("fabric"),
            "tags": item.get("tags") or [],
        }
        for item in retrieved.matched_wardrobe_items
    ]
    return {
        "style_dna": ctx.get("style_dna"),
        "preferred_colors": ctx.get("preferred_colors"),
        "selected_aesthetics": ctx.get("selected_aesthetics"),
        "preferences": ctx.get("preferences"),
        "preferred_brands": ctx.get("preferred_brands"),
        "body_proportion_preferences": ctx.get("body_proportion_preferences"),
        "matched_wardrobe_items": safe_items,
        "relevant_existing_outfits": retrieved.relevant_outfits,
    }


def _build_ai_knowledge_context(retrieved: RetrievedAssistantContext) -> list[str]:
    return [
        f"{snip['document_title']} (chunk {snip['chunk_index'] + 1}): {snip['text']}"
        for snip in retrieved.knowledge_snippets
        if str(snip.get("text") or "").strip()
    ]


def _reuse_or_persist_user_message(
    db: Session,
    user_id: int,
    conversation_id: int,
    *,
    question: str,
    image_url: str | None,
) -> tuple[Message, list[dict[str, str]]]:
    """Persist the user prompt (reusing an identical trailing unanswered prompt on retry)."""
    clean_q = question.strip()
    recent = get_recent_conversation_messages(db, user_id, conversation_id, limit=1)
    if recent:
        last_msg = recent[-1]
        if (
            last_msg.role == "user"
            and last_msg.content == clean_q
            and last_msg.image_url == image_url
        ):
            prior_history = get_authorized_chat_history(db, user_id, conversation_id, limit=21)
            history_before_turn = [
                {"role": str(m["role"]), "content": str(m["content"])}
                for m in prior_history
                if m["id"] != last_msg.id and m["role"] in {"user", "assistant"}
            ]
            return last_msg, history_before_turn

    # Capture prior history before appending the new user turn
    prior_history = [
        {"role": str(m["role"]), "content": str(m["content"])}
        for m in get_authorized_chat_history(db, user_id, conversation_id, limit=20)
        if m["role"] in {"user", "assistant"}
    ]
    user_msg = persist_user_message(
        db,
        user_id,
        conversation_id,
        content=clean_q,
        image_url=image_url,
        auto_commit=True,
    )
    db.refresh(user_msg)
    return user_msg, prior_history


def create_user_conversation(
    db: Session,
    user_id: int,
    *,
    title: str | None = None,
) -> Conversation:
    """Create a new conversation owned by ``user_id``."""
    conv = start_assistant_conversation(db, user_id, title=title, auto_commit=True)
    db.refresh(conv)
    return conv


def list_user_conversations(
    db: Session,
    user_id: int,
    *,
    limit: int = 20,
    offset: int = 0,
) -> list[Conversation]:
    """List conversations owned by ``user_id``."""
    return list_conversations(db, user_id, limit=limit, offset=offset)


def get_user_conversation_with_messages(
    db: Session,
    user_id: int,
    conversation_id: int,
    *,
    limit: int = 50,
    offset: int = 0,
) -> tuple[Conversation, list[Message]]:
    """Retrieve an owned conversation and its chronological messages."""
    conv = require_conversation(db, user_id, conversation_id)
    messages = list_conversation_messages(
        db,
        user_id,
        conversation_id,
        limit=limit,
        offset=offset,
    )
    return conv, messages


def rename_user_conversation(
    db: Session,
    user_id: int,
    conversation_id: int,
    title: str | None,
) -> Conversation:
    """Update the title of an owned conversation."""
    with transaction_scope(db):
        conv = update_conversation_title(db, user_id, conversation_id, title)
    db.refresh(conv)
    return conv


def delete_user_conversation(db: Session, user_id: int, conversation_id: int) -> None:
    """Delete an owned conversation and cascade to its messages."""
    with transaction_scope(db):
        delete_conversation(db, user_id, conversation_id)


def process_assistant_turn(
    db: Session,
    user_id: int,
    *,
    question: str,
    conversation_id: int | None = None,
    title: str | None = None,
    image_url: str | None = None,
    ai_client: AIServiceClientProtocol | None = None,
) -> AssistantTurnResult:
    """Execute authorized assistant turn via standalone AI service using short DB transactions."""
    authorized_image_url = authorize_user_image_reference(db, user_id, image_url)

    if conversation_id is None:
        auto_title = title.strip() if title and title.strip() else question.strip()[:80]
        conv = create_user_conversation(db, user_id, title=auto_title)
        target_conv_id = conv.id
    else:
        require_conversation(db, user_id, conversation_id)
        target_conv_id = conversation_id

    user_msg, prior_history = _reuse_or_persist_user_message(
        db,
        user_id,
        target_conv_id,
        question=question,
        image_url=authorized_image_url,
    )

    retrieved = retrieve_relevant_context(db, user_id, target_conv_id, question)
    client = ai_client or get_ai_service_client()

    if not client.is_configured():
        raise APIError(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI assistant service is not configured.",
            error_code="ai_service_not_configured",
        )

    try:
        ai_result = client.chat(
            message=question,
            history=prior_history,
            user_context=_build_ai_service_user_context(retrieved),
            knowledge_context=_build_ai_knowledge_context(retrieved),
            image_url=authorized_image_url,
        )
    except AIProviderNotConfiguredError as exc:
        logger.warning("AI service configuration incomplete: %s", exc)
        raise APIError(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI assistant service is unavailable due to missing configuration.",
            error_code="ai_service_not_configured",
        ) from exc
    except AIProviderTimeoutError as exc:
        logger.warning("AI service timeout for conversation_id=%s", target_conv_id)
        raise APIError(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="AI assistant request timed out. Please retry.",
            error_code="ai_service_timeout",
        ) from exc
    except AIProviderInvocationError as exc:
        logger.warning("AI service invocation failed (%s)", exc)
        raise APIError(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI assistant service is temporarily unavailable.",
            error_code="ai_service_unavailable",
        ) from exc

    assistant_msg = persist_assistant_reply(
        db,
        user_id,
        target_conv_id,
        content=ai_result.reply,
        auto_commit=True,
    )
    db.refresh(assistant_msg)

    return AssistantTurnResult(
        conversation_id=target_conv_id,
        user_message=user_msg,
        assistant_message=assistant_msg,
        response_source="ai_service",
        ai_provider_configured=True,
        provider="ai_service",
        model=ai_result.model,
        provider_status="ok",
        configuration_note=None,
        retrieved=retrieved,
        sources=ai_result.sources,
    )
