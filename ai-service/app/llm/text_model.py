"""Groq chat-completion wrapper shared by text and vision models."""

from typing import Any

from app.llm.model_registry import CHAT_MODEL
from app.llm.groq_client import get_groq_client


def generate_text(
    messages: list[dict[str, Any]],
    *,
    model: str = CHAT_MODEL,
    max_completion_tokens: int = 900,
    temperature: float | None = None,
    reasoning_effort: str | None = None,
    response_format: dict[str, Any] | None = None,
) -> str:
    """Generate a text response with the configured Groq key and selected model."""
    parameters: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "max_completion_tokens": max_completion_tokens,
    }
    if temperature is not None:
        parameters["temperature"] = temperature
    if reasoning_effort is not None:
        parameters["reasoning_effort"] = reasoning_effort
    if response_format is not None:
        parameters["response_format"] = response_format
    completion = get_groq_client().chat.completions.create(**parameters)
    return (completion.choices[0].message.content or "").strip()
