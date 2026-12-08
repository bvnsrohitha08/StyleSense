"""Groq chat-completion wrapper shared by text and vision models."""

from collections.abc import Callable
from time import perf_counter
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
    on_metrics: Callable[[dict[str, int | float | None]], None] | None = None,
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
    started = perf_counter()
    try:
        completion = get_groq_client().chat.completions.create(**parameters)
        text = (completion.choices[0].message.content or "").strip()
        usage = getattr(completion, "usage", None)
        metrics = {
            "success": 1,
            "elapsed_seconds": round(perf_counter() - started, 4),
            "prompt_tokens": getattr(usage, "prompt_tokens", None),
            "completion_tokens": getattr(usage, "completion_tokens", None),
            "total_tokens": getattr(usage, "total_tokens", None),
            "response_characters": len(text),
        }
    except Exception:
        metrics = {"success": 0, "elapsed_seconds": round(perf_counter() - started, 4)}
        if on_metrics is not None:
            try:
                on_metrics(metrics)
            except Exception:
                pass
        raise
    if on_metrics is not None:
        try:
            on_metrics(metrics)
        except Exception:
            pass
    return text
