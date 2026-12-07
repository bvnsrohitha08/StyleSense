"""Validated internal request and response contracts for stylist chat."""

import json
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.config import MAX_HISTORY_TURNS, MAX_MESSAGE_CHARS
from app.utils.image_input import MAX_IMAGE_REFERENCE_CHARS, validate_image_reference


class ChatTurn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=MAX_MESSAGE_CHARS)


class FashionChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    message: str = Field(min_length=1, max_length=MAX_MESSAGE_CHARS)
    image_url: str | None = Field(default=None, max_length=MAX_IMAGE_REFERENCE_CHARS)
    history: list[ChatTurn] = Field(default_factory=list, max_length=MAX_HISTORY_TURNS)
    user_context: dict[str, Any] = Field(default_factory=dict)
    knowledge_context: list[Annotated[str, Field(max_length=4000)]] = Field(
        default_factory=list,
        max_length=8,
    )

    @field_validator("user_context")
    @classmethod
    def bound_user_context(cls, value: dict[str, Any]) -> dict[str, Any]:
        if len(json.dumps(value, ensure_ascii=False, default=str)) > 30000:
            raise ValueError("user_context exceeds the 30000-character limit")
        return value

    @field_validator("history")
    @classmethod
    def bound_history_chars(cls, value: list[ChatTurn]) -> list[ChatTurn]:
        if sum(len(turn.content) for turn in value) > 12000:
            raise ValueError("combined history exceeds the 12000-character limit")
        return value

    @field_validator("knowledge_context")
    @classmethod
    def bound_knowledge_context_chars(cls, value: list[str]) -> list[str]:
        if sum(map(len, value)) > 8000:
            raise ValueError("combined knowledge_context exceeds the 8000-character limit")
        return value

    @field_validator("image_url")
    @classmethod
    def validate_image(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return validate_image_reference(value)


class KnowledgeSource(BaseModel):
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
    source_metadata: dict[str, Any] | None = None


class FashionChatResponse(BaseModel):
    reply: str
    model: str
    sources: list[KnowledgeSource] = Field(default_factory=list)
