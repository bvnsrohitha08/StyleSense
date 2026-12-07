"""Qwen vision inference through the same authenticated Groq client."""

from collections.abc import Callable
from typing import Any

from app.llm.model_registry import VISION_MODEL
from app.llm.text_model import generate_text


def generate_vision_text(
    messages: list[dict[str, Any]],
    *,
    json_mode: bool = False,
    on_metrics: Callable[[dict[str, int | float | None]], None] | None = None,
) -> str:
    """Generate text from text-only or multimodal Groq chat messages."""
    parameters = {
        "model": VISION_MODEL,
        "max_completion_tokens": 1200,
        "temperature": 0.7,
        "reasoning_effort": "none",
        "response_format": {"type": "json_object"} if json_mode else None,
    }
    if on_metrics is not None:
        return generate_text(messages, **parameters, on_metrics=on_metrics)
    return generate_text(messages, **parameters)
