"""Internal HTTP client for the standalone StyleSense AI service."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from typing import Any, Protocol

import httpx

from app.config import settings

MAX_AI_MESSAGE_CHARS = 4000
MAX_AI_HISTORY_TURNS = 20
MAX_AI_USER_CONTEXT_CHARS = 30000
MAX_AI_KNOWLEDGE_ITEMS = 8
MAX_AI_KNOWLEDGE_ITEM_CHARS = 4000


class AIProviderError(Exception):
    """Base error for AI service configuration or invocation failures."""


class AIProviderNotConfiguredError(AIProviderError):
    """Raised when AI_SERVICE_URL or AI_SERVICE_SECRET is not configured."""


class AIProviderTimeoutError(AIProviderError):
    """Raised when an internal AI service request times out."""


class AIProviderInvocationError(AIProviderError):
    """Raised when an internal AI service request fails or returns invalid output."""


@dataclass(frozen=True, slots=True)
class KnowledgeSourceItem:
    """Validated source attribution entry returned by the RAG AI service."""

    title: str
    source: str
    chunk_index: int
    score: float


@dataclass(frozen=True, slots=True)
class AIServiceChatResult:
    """Validated chat response returned by POST /assistant/chat."""

    reply: str
    model: str
    sources: list[KnowledgeSourceItem] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class VisionAnalysisResult:
    """Validated vision response returned by POST /vision/analyze."""

    description: str
    model: str


class AIServiceClientProtocol(Protocol):
    """Contract for communicating with the standalone StyleSense AI service."""

    def is_configured(self) -> bool: ...

    def chat(
        self,
        *,
        message: str,
        history: list[dict[str, str]],
        user_context: dict[str, Any],
        knowledge_context: list[str],
        image_url: str | None = None,
    ) -> AIServiceChatResult: ...

    def analyze_vision(
        self,
        *,
        prompt: str,
        image_url: str,
    ) -> VisionAnalysisResult: ...


def _bound_user_context(raw_context: dict[str, Any]) -> dict[str, Any]:
    """Ensure serialized user_context fits inside the AI service's 30,000-char limit."""
    encoded = json.dumps(raw_context, ensure_ascii=False, default=str)
    if len(encoded) <= MAX_AI_USER_CONTEXT_CHARS:
        return json.loads(encoded)

    trimmed = dict(raw_context)
    for shrink_key in ("matched_wardrobe_items", "relevant_existing_outfits", "body_proportion_preferences"):
        if shrink_key in trimmed and isinstance(trimmed[shrink_key], list):
            items = list(trimmed[shrink_key])
            while items and len(json.dumps(trimmed, ensure_ascii=False, default=str)) > MAX_AI_USER_CONTEXT_CHARS:
                items.pop()
                trimmed[shrink_key] = items
    encoded_trimmed = json.dumps(trimmed, ensure_ascii=False, default=str)
    if len(encoded_trimmed) <= MAX_AI_USER_CONTEXT_CHARS:
        return json.loads(encoded_trimmed)

    minimal = {
        "style_dna": raw_context.get("style_dna"),
        "preferred_colors": list(raw_context.get("preferred_colors") or [])[:10],
        "preferences": raw_context.get("preferences"),
    }
    return json.loads(json.dumps(minimal, ensure_ascii=False, default=str))


def _bound_knowledge_context(snippets: list[str]) -> list[str]:
    bounded: list[str] = []
    for raw in snippets:
        clean = raw.strip()
        if not clean:
            continue
        bounded.append(clean[:MAX_AI_KNOWLEDGE_ITEM_CHARS])
        if len(bounded) >= MAX_AI_KNOWLEDGE_ITEMS:
            break
    return bounded


def _parse_sources(raw_sources: object) -> list[KnowledgeSourceItem]:
    if raw_sources is None:
        return []
    if not isinstance(raw_sources, list):
        raise AIProviderInvocationError("AI service returned malformed sources metadata.")

    parsed: list[KnowledgeSourceItem] = []
    for item in raw_sources:
        if not isinstance(item, dict):
            raise AIProviderInvocationError("AI service returned a malformed source entry.")
        title = item.get("title")
        source = item.get("source")
        chunk_index = item.get("chunk_index")
        score = item.get("score")
        if (
            not isinstance(title, str)
            or not isinstance(source, str)
            or isinstance(chunk_index, bool)
            or not isinstance(chunk_index, int)
            or isinstance(score, bool)
            or not isinstance(score, (int, float))
        ):
            raise AIProviderInvocationError("AI service returned incomplete source fields.")
        parsed.append(
            KnowledgeSourceItem(
                title=title,
                source=source,
                chunk_index=chunk_index,
                score=float(score),
            )
        )
    return parsed


def _build_http_client(timeout_seconds: float) -> httpx.Client:
    return httpx.Client(timeout=timeout_seconds)


class StandaloneAIServiceClient:
    """HTTP adapter from FastAPI backend to standalone AI service (:8002)."""

    def __init__(
        self,
        *,
        base_url: str | None = None,
        service_secret: str | None = None,
        timeout_seconds: float | None = None,
        http_client: httpx.Client | None = None,
    ) -> None:
        self.base_url = (base_url if base_url is not None else settings.ai_service_url).strip().rstrip("/")
        self.service_secret = (
            service_secret if service_secret is not None else settings.ai_service_secret
        ).strip()
        self.timeout_seconds = (
            timeout_seconds if timeout_seconds is not None else settings.ai_service_timeout_seconds
        )
        self._http_client = http_client

    def is_configured(self) -> bool:
        """Return True when both internal AI URL and shared secret are set."""
        return bool(self.base_url and self.service_secret)

    def _post_json(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        if not self.is_configured():
            raise AIProviderNotConfiguredError(
                "Standalone AI service is not configured (set AI_SERVICE_URL and AI_SERVICE_SECRET)."
            )

        endpoint = f"{self.base_url}{path}"
        headers = {
            "X-AI-Service-Secret": self.service_secret,
            "Content-Type": "application/json",
        }

        try:
            if self._http_client is not None:
                response = self._http_client.post(endpoint, headers=headers, json=payload)
            else:
                with _build_http_client(self.timeout_seconds) as client:
                    response = client.post(endpoint, headers=headers, json=payload)
            response.raise_for_status()
            body = response.json()
        except httpx.TimeoutException as exc:
            raise AIProviderTimeoutError("AI service request timed out.") from exc
        except httpx.ConnectError as exc:
            raise AIProviderInvocationError("Unable to reach standalone AI service.") from exc
        except httpx.HTTPStatusError as exc:
            status_code = exc.response.status_code
            if status_code in (401, 403):
                raise AIProviderInvocationError("AI service rejected internal credentials.") from exc
            if status_code == 422:
                raise AIProviderInvocationError("AI service rejected request validation.") from exc
            if status_code == 503:
                raise AIProviderNotConfiguredError("AI service provider credentials are not configured.") from exc
            raise AIProviderInvocationError(
                f"AI service returned unexpected HTTP {status_code}."
            ) from exc
        except (httpx.RequestError, ValueError) as exc:
            raise AIProviderInvocationError("Invalid or unreachable response from AI service.") from exc

        if not isinstance(body, dict):
            raise AIProviderInvocationError("AI service returned a non-object JSON payload.")
        return body

    def chat(
        self,
        *,
        message: str,
        history: list[dict[str, str]],
        user_context: dict[str, Any],
        knowledge_context: list[str],
        image_url: str | None = None,
    ) -> AIServiceChatResult:
        """Invoke POST /assistant/chat on the standalone AI service."""
        clean_history = [
            {"role": str(turn["role"]), "content": str(turn["content"])[:MAX_AI_MESSAGE_CHARS]}
            for turn in history[-MAX_AI_HISTORY_TURNS:]
            if turn.get("role") in {"user", "assistant"} and str(turn.get("content") or "").strip()
        ]
        payload: dict[str, Any] = {
            "message": message.strip()[:MAX_AI_MESSAGE_CHARS],
            "history": clean_history,
            "user_context": _bound_user_context(user_context),
            "knowledge_context": _bound_knowledge_context(knowledge_context),
        }
        if image_url is not None:
            payload["image_url"] = image_url

        body = self._post_json("/assistant/chat", payload)
        reply = body.get("reply")
        model = body.get("model")
        if not isinstance(reply, str) or not reply.strip():
            raise AIProviderInvocationError("AI service returned an empty or invalid reply.")
        if not isinstance(model, str) or not model.strip():
            raise AIProviderInvocationError("AI service returned a missing model identifier.")
        sources = _parse_sources(body.get("sources"))
        return AIServiceChatResult(reply=reply.strip(), model=model.strip(), sources=sources)

    def analyze_vision(
        self,
        *,
        prompt: str,
        image_url: str,
    ) -> VisionAnalysisResult:
        """Invoke POST /vision/analyze on the standalone AI service."""
        payload = {
            "prompt": prompt.strip()[:2000],
            "image_url": image_url,
        }
        body = self._post_json("/vision/analyze", payload)
        description = body.get("description")
        model = body.get("model")
        if not isinstance(description, str) or not description.strip():
            raise AIProviderInvocationError("AI vision service returned an empty description.")
        if not isinstance(model, str) or not model.strip():
            raise AIProviderInvocationError("AI vision service returned a missing model identifier.")
        return VisionAnalysisResult(description=description.strip(), model=model.strip())


def get_ai_service_client() -> StandaloneAIServiceClient:
    """Build the default standalone AI service HTTP client from runtime settings."""
    return StandaloneAIServiceClient()
