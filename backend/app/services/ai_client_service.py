"""Configurable external LLM client interface and OpenAI-compatible HTTP adapter."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

import httpx

from app.config import settings


class AIProviderError(Exception):
    """Base error for AI provider configuration or invocation failures."""


class AIProviderNotConfiguredError(AIProviderError):
    """Raised when an external AI provider API key or endpoint is not configured."""


class AIProviderInvocationError(AIProviderError):
    """Raised when an external AI provider request fails, times out, or returns invalid output."""


@dataclass(frozen=True, slots=True)
class LLMGenerationResult:
    """Normalized text generation response from an AI provider."""

    content: str
    provider: str
    model: str


class FashionLLMClientProtocol(Protocol):
    """Provider-agnostic interface for chat completion generation."""

    def is_configured(self) -> bool: ...

    def generate_chat_completion(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.4,
        max_tokens: int = 500,
    ) -> LLMGenerationResult: ...


class OpenAICompatibleLLMClient:
    """HTTP client for OpenAI-compatible chat completions (e.g., Groq, OpenAI)."""

    def __init__(
        self,
        *,
        provider: str | None = None,
        api_key: str | None = None,
        model: str | None = None,
        base_url: str | None = None,
        timeout_seconds: float | None = None,
    ) -> None:
        self.provider = (provider if provider is not None else settings.ai_provider).strip() or "openai_compatible"
        self.api_key = (api_key if api_key is not None else settings.ai_api_key).strip()
        self.model = (model if model is not None else settings.ai_model).strip()
        self.base_url = (base_url if base_url is not None else settings.ai_base_url).strip().rstrip("/")
        self.timeout_seconds = (
            timeout_seconds if timeout_seconds is not None else settings.ai_timeout_seconds
        )

    def is_configured(self) -> bool:
        """Return True when API credentials, base URL, and model name are configured."""
        return bool(self.api_key and self.base_url and self.model)

    def generate_chat_completion(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.4,
        max_tokens: int = 500,
    ) -> LLMGenerationResult:
        """Send chat messages to the configured LLM endpoint and return assistant text."""
        if not self.is_configured():
            raise AIProviderNotConfiguredError(
                "AI provider is not configured. Set AI_API_KEY in backend/.env."
            )

        endpoint = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        try:
            with httpx.Client(timeout=self.timeout_seconds) as client:
                response = client.post(endpoint, headers=headers, json=payload)
                response.raise_for_status()
                body = response.json()
        except httpx.TimeoutException as exc:
            raise AIProviderInvocationError("AI provider request timed out.") from exc
        except httpx.HTTPStatusError as exc:
            raise AIProviderInvocationError(
                f"AI provider returned HTTP {exc.response.status_code}."
            ) from exc
        except (httpx.RequestError, ValueError) as exc:
            raise AIProviderInvocationError("Failed to communicate with AI provider.") from exc

        choices = body.get("choices")
        if not isinstance(choices, list) or not choices:
            raise AIProviderInvocationError("AI provider returned an empty choices payload.")
        message = choices[0].get("message") if isinstance(choices[0], dict) else None
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str) or not content.strip():
            raise AIProviderInvocationError("AI provider returned empty assistant content.")

        return LLMGenerationResult(
            content=content.strip(),
            provider=self.provider,
            model=self.model,
        )


def get_llm_client() -> OpenAICompatibleLLMClient:
    """Build the default configured LLM client from runtime settings."""
    return OpenAICompatibleLLMClient()
