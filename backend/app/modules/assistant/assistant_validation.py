"""Pydantic v2 request and response schemas for AI Fashion Assistant and RAG."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, field_validator

from app.schemas.common import ORMResponseSchema, StrictInputSchema
from app.services.image_storage_service import MAX_IMAGE_REFERENCE_CHARS


def _clean_optional_image(value: str | None) -> str | None:
    if value is None:
        return None
    clean = value.strip()
    return clean or None


class ConversationCreateRequest(StrictInputSchema):
    """Validated payload for creating a new assistant conversation."""

    title: str | None = Field(default=None, max_length=200)

    @field_validator("title")
    @classmethod
    def _clean_title(cls, value: str | None) -> str | None:
        if value is None:
            return None
        clean = value.strip()
        return clean or None


class ConversationUpdateRequest(StrictInputSchema):
    """Validated payload for updating a conversation's title."""

    title: str | None = Field(default=None, max_length=200)


class AssistantMessageRequest(StrictInputSchema):
    """Validated payload for sending a user message inside an existing conversation."""

    message: str = Field(min_length=1, max_length=4000)
    image_url: str | None = Field(default=None, max_length=MAX_IMAGE_REFERENCE_CHARS)

    @field_validator("message")
    @classmethod
    def _require_non_blank(cls, value: str) -> str:
        clean = value.strip()
        if not clean:
            raise ValueError("Message cannot be empty.")
        return clean

    @field_validator("image_url")
    @classmethod
    def _normalize_image_url(cls, value: str | None) -> str | None:
        return _clean_optional_image(value)


class AssistantChatRequest(StrictInputSchema):
    """Validated payload for sending a chat message (optionally creating a conversation)."""

    message: str = Field(min_length=1, max_length=4000)
    conversation_id: int | None = Field(default=None, ge=1)
    title: str | None = Field(default=None, max_length=200)
    image_url: str | None = Field(default=None, max_length=MAX_IMAGE_REFERENCE_CHARS)

    @field_validator("message")
    @classmethod
    def _require_non_blank(cls, value: str) -> str:
        clean = value.strip()
        if not clean:
            raise ValueError("Message cannot be empty.")
        return clean

    @field_validator("image_url")
    @classmethod
    def _normalize_image_url(cls, value: str | None) -> str | None:
        return _clean_optional_image(value)


class AssistantMessageResponse(ORMResponseSchema):
    """Serialized conversation message."""

    id: int
    conversation_id: int
    role: str
    content: str
    image_url: str | None = None
    created_at: datetime


class ConversationResponse(ORMResponseSchema):
    """Serialized conversation summary."""

    id: int
    title: str | None = None
    created_at: datetime
    updated_at: datetime


class ConversationDetailResponse(ConversationResponse):
    """Serialized conversation with its chronological message history."""

    messages: list[AssistantMessageResponse]


class KnowledgeSourceResponse(BaseModel):
    """Source attribution entry returned from the RAG AI service."""

    title: str
    source: str
    chunk_index: int
    score: float
    source_title: str | None = None
    publisher: str | None = None
    source_license: str | None = None
    license_url: str | None = None
    accessed_at: str | None = None
    provenance_type: str | None = None


class RetrievedContextSummary(BaseModel):
    """Transparent summary of user-scoped context retrieved via RAG for a turn."""

    style_dna_used: bool
    preferred_colors: list[str]
    selected_aesthetics: list[str]
    preferences_used: bool
    body_profile_used: bool
    matched_wardrobe_items: list[dict[str, Any]]
    relevant_outfits: list[dict[str, Any]]
    knowledge_snippets_count: int
    history_messages_used: int


class AssistantChatTurnResponse(BaseModel):
    """Response for a conversational fashion assistant turn."""

    conversation_id: int
    user_message: AssistantMessageResponse
    assistant_message: AssistantMessageResponse
    response_source: str
    ai_provider_configured: bool
    provider: str | None = None
    model: str | None = None
    provider_status: str
    configuration_note: str | None = None
    sources: list[KnowledgeSourceResponse] = Field(default_factory=list)
    retrieved_context: RetrievedContextSummary
