"""Stateless image-to-text analysis through the configured Groq vision model."""

import json
import logging
from collections.abc import Callable

from app.config import AI_SERVICE_ROOT
from app.llm.groq_client import AIConfigurationError
from app.llm.model_registry import VISION_MODEL
from app.llm.vision_model import generate_vision_text
from app.schemas.vision import VisionAnalyzeResponse

logger = logging.getLogger(__name__)
VISION_PROMPT_PATH = AI_SERVICE_ROOT / "app" / "prompts" / "image_to_text.txt"


class VisionProviderError(RuntimeError):
    """Raised when Groq vision inference fails or returns no text."""


def analyze_image(
    prompt: str,
    image_url: str,
    *,
    metrics_callback: Callable[[dict[str, int | float | None]], None] | None = None,
) -> VisionAnalyzeResponse:
    system_prompt = VISION_PROMPT_PATH.read_text(encoding="utf-8").strip()
    messages = [
        {"role": "system", "content": system_prompt},
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": image_url}},
            ],
        },
    ]
    try:
        raw_response = (
            generate_vision_text(messages, json_mode=True, on_metrics=metrics_callback)
            if metrics_callback is not None
            else generate_vision_text(messages, json_mode=True)
        )
    except AIConfigurationError:
        raise
    except Exception as exc:
        logger.error("Groq vision request failed (%s)", type(exc).__name__)
        raise VisionProviderError("Groq vision did not return a response") from exc
    if not raw_response:
        raise VisionProviderError("Groq vision returned an empty response")
    try:
        parsed = json.loads(raw_response)
        return VisionAnalyzeResponse.model_validate({**parsed, "model": VISION_MODEL})
    except (json.JSONDecodeError, TypeError, ValueError) as exc:
        logger.warning("Groq vision returned invalid structured output")
        raise VisionProviderError("Groq vision returned invalid structured output") from exc
