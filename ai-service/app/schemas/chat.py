"""Validated request and response models for stylist chat."""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.config import MAX_CHAT_MESSAGE_CHARS, MAX_HISTORY_MESSAGES


class ChatTurn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=MAX_CHAT_MESSAGE_CHARS)


class FashionChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str = Field(min_length=1, max_length=MAX_CHAT_MESSAGE_CHARS)
    user_context: dict[str, Any] = Field(default_factory=dict)
    history: list[ChatTurn] = Field(default_factory=list, max_length=MAX_HISTORY_MESSAGES)


class FashionChatResponse(BaseModel):
    reply: str
    model: str
