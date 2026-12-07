"""Qwen vision inference through the same authenticated Groq client."""

from typing import Any

from app.llm.model_registry import VISION_MODEL
from app.llm.text_model import generate_text


def generate_vision_text(
    messages: list[dict[str, Any]],
    *,
    json_mode: bool = False,
) -> str:
    """Generate text from text-only or multimodal Groq chat messages."""
    return generate_text(
        messages,
        model=VISION_MODEL,
        max_completion_tokens=1200,
        temperature=0.7,
        reasoning_effort="none",
        response_format={"type": "json_object"} if json_mode else None,
    )
