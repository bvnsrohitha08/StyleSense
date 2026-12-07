"""RAG retrieval, prompt construction, and conversation management for the Fashion Assistant."""

from __future__ import annotations

from dataclasses import dataclass
import json
import logging
import re
from typing import Any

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
    list_conversation_messages,
    list_conversations,
    require_conversation,
    update_conversation_title,
)
from app.modules.recommendations.repository import list_outfits
from app.services.ai_client_service import (
    AIProviderInvocationError,
    AIProviderNotConfiguredError,
    FashionLLMClientProtocol,
    get_llm_client,
)
from app.services.database_service import transaction_scope

logger = logging.getLogger(__name__)

_STOPWORDS = frozenset(
    {
        "a",
        "an",
        "and",
        "are",
        "can",
        "do",
        "for",
        "from",
        "how",
        "i",
        "in",
        "is",
        "it",
        "me",
        "my",
        "of",
        "on",
        "or",
        "should",
        "suggest",
        "the",
        "to",
        "wear",
        "what",
        "which",
        "with",
        "you",
        "your",
        "outfit",
        "outfits",
        "style",
        "match",
        "existing",
        "wardrobe",
        "closet",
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
    """Structured user-scoped RAG payload retrieved for one assistant turn."""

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
    """Retrieve authorized indexed knowledge chunks from SQLite when FAISS is unavailable."""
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
    """Retrieve query-relevant, strictly user-scoped StyleSense RAG context."""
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

    wardrobe_candidates = get_wardrobe_for_ai(
        db,
        user_id,
        limit=50,
        offset=0,
    )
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
    history = get_authorized_chat_history(db, user_id, conversation_id, limit=10)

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


def _build_llm_messages(
    question: str,
    retrieved: RetrievedAssistantContext,
) -> list[dict[str, str]]:
    ctx = retrieved.user_context
    prompt_context: dict[str, Any] = {
        "style_dna": ctx.get("style_dna"),
        "preferred_colors": ctx.get("preferred_colors"),
        "selected_aesthetics": ctx.get("selected_aesthetics"),
        "preferences": ctx.get("preferences"),
        "preferred_brands": ctx.get("preferred_brands"),
        "body_proportion_preferences": ctx.get("body_proportion_preferences"),
        "matched_wardrobe_items": retrieved.matched_wardrobe_items,
        "relevant_existing_outfits": retrieved.relevant_outfits,
        "retrieved_knowledge": retrieved.knowledge_snippets,
    }
    system_prompt = (
        "You are StyleSense, a personalized fashion assistant. "
        "Answer the user's question concisely using ONLY the retrieved StyleSense user context below. "
        "Never claim the user owns a clothing item that is not listed in matched_wardrobe_items. "
        "If the user's wardrobe or personalization profile is missing relevant data, state that clearly "
        "and give practical styling guidance.\n\n"
        f"RETRIEVED_CONTEXT:\n{json.dumps(prompt_context, default=str)}"
    )

    messages: list[dict[str, str]] = [{"role": "system", "content": system_prompt}]
    for msg in retrieved.history_messages:
        role = msg.get("role")
        content = msg.get("content")
        if role in {"user", "assistant"} and isinstance(content, str) and content.strip():
            messages.append({"role": role, "content": content})
    if not retrieved.history_messages or retrieved.history_messages[-1].get("content") != question:
        messages.append({"role": "user", "content": question})
    return messages


def _build_grounded_fallback_reply(
    question: str,
    retrieved: RetrievedAssistantContext,
    *,
    reason_label: str,
) -> str:
    """Assemble an honest deterministic reply strictly from retrieved user data."""
    ctx = retrieved.user_context
    style_dna = ctx.get("style_dna") or {}
    preferred_colors = ctx.get("preferred_colors") or []
    aesthetics = [a.get("name") for a in (ctx.get("selected_aesthetics") or []) if a.get("name")]
    prefs = ctx.get("preferences") or {}
    fabrics = prefs.get("preferred_fabrics") or []
    fit = prefs.get("preferred_fit")
    body_notes = ctx.get("body_proportion_preferences") or []
    items = retrieved.matched_wardrobe_items
    outfits = retrieved.relevant_outfits

    lines: list[str] = [
        f"[Context-grounded styling response — {reason_label}; no external LLM was invoked.]"
    ]

    if style_dna or preferred_colors or aesthetics or fabrics or fit:
        profile_bits: list[str] = []
        if style_dna.get("user_type"):
            profile_bits.append(f"Style DNA: {style_dna['user_type']}")
        if preferred_colors:
            profile_bits.append(f"Preferred colors: {', '.join(preferred_colors)}")
        if aesthetics:
            profile_bits.append(f"Aesthetics: {', '.join(aesthetics)}")
        if fabrics:
            profile_bits.append(f"Preferred fabrics: {', '.join(fabrics)}")
        if fit:
            profile_bits.append(f"Preferred fit: {fit}")
        lines.append("Personalization retrieved: " + " | ".join(profile_bits) + ".")
    else:
        lines.append(
            "Personalization profile: No Style DNA or preference settings are saved yet."
        )

    if body_notes:
        lines.append(
            f"Confirmed body-profile notes considered ({len(body_notes)} record(s) available)."
        )

    if items:
        item_summaries = [
            f"{it['name']} ({it['category']}"
            + (f", {it['color']}" if it.get("color") else "")
            + (f", {it['fabric']}" if it.get("fabric") else "")
            + ")"
            for it in items[:5]
        ]
        lines.append("Relevant wardrobe items you own: " + "; ".join(item_summaries) + ".")
    else:
        lines.append(
            "Wardrobe status: You do not currently have matching active items in your digital wardrobe."
        )

    if outfits:
        outfit_summaries = [
            f"{o['name']}" + (f" ({o['occasion']})" if o.get("occasion") else "")
            for o in outfits[:3]
        ]
        lines.append("Relevant saved/generated outfits: " + "; ".join(outfit_summaries) + ".")

    if retrieved.occasion or retrieved.season:
        context_parts = [
            p
            for p in (
                f"occasion '{retrieved.occasion}'" if retrieved.occasion else None,
                f"season '{retrieved.season}'" if retrieved.season else None,
            )
            if p
        ]
        lines.append(
            f"Styling guidance for {' and '.join(context_parts)}: "
            "Pair your closest-matching owned pieces above using clean proportions and neutral anchors "
            "aligned with your saved colors/fabrics."
        )
    elif "color" in question.lower() and preferred_colors:
        lines.append(
            f"Color guidance: Stick to your saved palette ({', '.join(preferred_colors)}) "
            "paired with timeless neutrals like ivory, navy, black, or beige."
        )
    else:
        lines.append(
            "Configure AI_API_KEY in backend/.env to enable full natural-language LLM responses."
        )

    return "\n".join(lines)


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
    llm_client: FashionLLMClientProtocol | None = None,
) -> AssistantTurnResult:
    """Execute full RAG chat turn: verify/create conversation, persist user msg, retrieve, generate, persist reply."""
    if conversation_id is None:
        auto_title = title.strip() if title and title.strip() else question.strip()[:80]
        conv = create_user_conversation(db, user_id, title=auto_title)
        target_conv_id = conv.id
    else:
        require_conversation(db, user_id, conversation_id)
        target_conv_id = conversation_id

    user_msg = persist_user_message(
        db,
        user_id,
        target_conv_id,
        content=question,
        auto_commit=True,
    )
    db.refresh(user_msg)

    retrieved = retrieve_relevant_context(db, user_id, target_conv_id, question)
    client = llm_client or get_llm_client()
    ai_configured = client.is_configured()

    response_source: str
    provider: str | None = None
    model: str | None = None
    provider_status: str
    configuration_note: str | None = None

    if not ai_configured:
        provider_status = "not_configured"
        response_source = "grounded_rule_based_fallback"
        configuration_note = (
            "External AI provider is not configured (set AI_API_KEY in backend/.env). "
            "Returned a deterministic response grounded in your retrieved StyleSense data."
        )
        reply_text = _build_grounded_fallback_reply(
            question,
            retrieved,
            reason_label="AI provider not configured",
        )
    else:
        llm_messages = _build_llm_messages(question, retrieved)
        try:
            llm_result = client.generate_chat_completion(llm_messages)
            reply_text = llm_result.content
            response_source = "llm"
            provider = llm_result.provider
            model = llm_result.model
            provider_status = "ok"
        except (AIProviderNotConfiguredError, AIProviderInvocationError) as exc:
            logger.warning("AI provider call failed during assistant turn: %s", exc)
            provider_status = "provider_error"
            response_source = "grounded_rule_based_fallback"
            configuration_note = (
                f"{exc} Returned a deterministic response grounded in your retrieved StyleSense data."
            )
            reply_text = _build_grounded_fallback_reply(
                question,
                retrieved,
                reason_label="AI provider unavailable",
            )

    assistant_msg = persist_assistant_reply(
        db,
        user_id,
        target_conv_id,
        content=reply_text,
        auto_commit=True,
    )
    db.refresh(assistant_msg)

    return AssistantTurnResult(
        conversation_id=target_conv_id,
        user_message=user_msg,
        assistant_message=assistant_msg,
        response_source=response_source,
        ai_provider_configured=ai_configured,
        provider=provider,
        model=model,
        provider_status=provider_status,
        configuration_note=configuration_note,
        retrieved=retrieved,
    )
