"""Reusable Groq client with explicit configuration failure behavior."""

from functools import lru_cache

from groq import Groq

from app.config import GROQ_API_KEY, GROQ_TIMEOUT_SECONDS


class AIConfigurationError(RuntimeError):
    """Raised when a required Groq setting is missing."""


@lru_cache(maxsize=1)
def get_groq_client() -> Groq:
    if not GROQ_API_KEY:
        raise AIConfigurationError("GROQ_API_KEY is not configured")
    return Groq(
        api_key=GROQ_API_KEY,
        timeout=GROQ_TIMEOUT_SECONDS,
        max_retries=2,
    )
