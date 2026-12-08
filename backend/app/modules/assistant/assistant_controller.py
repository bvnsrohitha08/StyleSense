"""Controller handlers for AI Fashion Assistant conversations and chat turns."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.modules.assistant.assistant_service import (
    AssistantTurnResult,
    create_user_conversation,
    delete_user_conversation,
    get_user_conversation_with_messages,
    list_user_conversations,
    process_assistant_turn,
    rename_user_conversation,
)
from app.modules.assistant.assistant_validation import (
    AssistantChatRequest,
    AssistantChatTurnResponse,
    AssistantMessageRequest,
    AssistantMessageResponse,
    ConversationCreateRequest,
    ConversationDetailResponse,
    ConversationResponse,
    ConversationUpdateRequest,
    KnowledgeSourceResponse,
    RetrievedContextSummary,
)
from app.schemas.common import MessageResponse, PaginatedResponse


def _serialize_turn(result: AssistantTurnResult) -> AssistantChatTurnResponse:
    ctx = result.retrieved.user_context
    aesthetics = [
        str(a.get("name"))
        for a in (ctx.get("selected_aesthetics") or [])
        if a.get("name")
    ]
    summary = RetrievedContextSummary(
        style_dna_used=ctx.get("style_dna") is not None,
        preferred_colors=list(ctx.get("preferred_colors") or []),
        selected_aesthetics=aesthetics,
        preferences_used=bool(
            (ctx.get("preferences") or {}).get("preferred_fabrics")
            or (ctx.get("preferences") or {}).get("preferred_fit")
            or (ctx.get("preferences") or {}).get("comfort_preferences")
        ),
        body_profile_used=bool(ctx.get("body_proportion_preferences")),
        matched_wardrobe_items=result.retrieved.matched_wardrobe_items,
        relevant_outfits=result.retrieved.relevant_outfits,
        knowledge_snippets_count=len(result.retrieved.knowledge_snippets),
        history_messages_used=len(result.retrieved.history_messages),
    )
    return AssistantChatTurnResponse(
        conversation_id=result.conversation_id,
        user_message=AssistantMessageResponse.model_validate(result.user_message),
        assistant_message=AssistantMessageResponse.model_validate(result.assistant_message),
        response_source=result.response_source,
        ai_provider_configured=result.ai_provider_configured,
        provider=result.provider,
        model=result.model,
        provider_status=result.provider_status,
        configuration_note=result.configuration_note,
        sources=[
            KnowledgeSourceResponse(
                title=src.title,
                source=src.source,
                chunk_index=src.chunk_index,
                score=src.score,
                source_title=src.source_title,
                publisher=src.publisher,
                source_license=src.source_license,
                license_url=src.license_url,
                accessed_at=src.accessed_at,
                provenance_type=src.provenance_type,
            )
            for src in result.sources
        ],
        retrieved_context=summary,
    )


def create_conversation_controller(
    db: Session,
    user_id: int,
    payload: ConversationCreateRequest,
) -> ConversationResponse:
    conv = create_user_conversation(db, user_id, title=payload.title)
    return ConversationResponse.model_validate(conv)


def list_conversations_controller(
    db: Session,
    user_id: int,
    *,
    limit: int,
    offset: int,
) -> PaginatedResponse[ConversationResponse]:
    conversations = list_user_conversations(db, user_id, limit=limit, offset=offset)
    items = [ConversationResponse.model_validate(c) for c in conversations]
    return PaginatedResponse(items=items, limit=limit, offset=offset, count=len(items))


def get_conversation_controller(
    db: Session,
    user_id: int,
    conversation_id: int,
    *,
    limit: int,
    offset: int,
) -> ConversationDetailResponse:
    conv, messages = get_user_conversation_with_messages(
        db,
        user_id,
        conversation_id,
        limit=limit,
        offset=offset,
    )
    return ConversationDetailResponse(
        id=conv.id,
        title=conv.title,
        created_at=conv.created_at,
        updated_at=conv.updated_at,
        messages=[AssistantMessageResponse.model_validate(m) for m in messages],
    )


def update_conversation_controller(
    db: Session,
    user_id: int,
    conversation_id: int,
    payload: ConversationUpdateRequest,
) -> ConversationResponse:
    conv = rename_user_conversation(db, user_id, conversation_id, payload.title)
    return ConversationResponse.model_validate(conv)


def delete_conversation_controller(
    db: Session,
    user_id: int,
    conversation_id: int,
) -> MessageResponse:
    delete_user_conversation(db, user_id, conversation_id)
    return MessageResponse(message="Conversation deleted.")


def send_message_controller(
    db: Session,
    user_id: int,
    conversation_id: int,
    payload: AssistantMessageRequest,
) -> AssistantChatTurnResponse:
    result = process_assistant_turn(
        db,
        user_id,
        question=payload.message,
        conversation_id=conversation_id,
        image_url=payload.image_url,
    )
    return _serialize_turn(result)


def chat_controller(
    db: Session,
    user_id: int,
    payload: AssistantChatRequest,
) -> AssistantChatTurnResponse:
    result = process_assistant_turn(
        db,
        user_id,
        question=payload.message,
        conversation_id=payload.conversation_id,
        title=payload.title,
        image_url=payload.image_url,
    )
    return _serialize_turn(result)
