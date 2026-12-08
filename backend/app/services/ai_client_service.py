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
MAX_AI_RECOMMENDATION_PAYLOAD_CHARS = 29000
MAX_AI_VERIFIED_CONTEXT_CHARS = 7500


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
    source_title: str | None = None
    publisher: str | None = None
    source_license: str | None = None
    license_url: str | None = None
    accessed_at: str | None = None
    provenance_type: str | None = None


@dataclass(frozen=True, slots=True)
class AIServiceChatResult:
    """Validated chat response returned by POST /assistant/chat."""

    reply: str
    model: str
    sources: list[KnowledgeSourceItem] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class VisionClothingItemResult:
    """Validated visible clothing item returned by POST /vision/analyze."""

    category: str
    visible_color: str = ""
    pattern: str = ""
    visible_details: str = ""


@dataclass(frozen=True, slots=True)
class VisionAnalysisResult:
    """Validated vision response returned by POST /vision/analyze."""

    description: str
    model: str
    items: list[VisionClothingItemResult] = field(default_factory=list)
    uncertainties: list[str] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class OutfitSuggestionItem:
    """Validated single outfit suggestion from POST /recommendations/outfits."""

    item_ids: list[int]
    rationale: str
    compatibility_score: float
    caveats: list[str] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class AIOutfitRecommendationsResult:
    """Validated outfit recommendation envelope from POST /recommendations/outfits."""

    outfits: list[OutfitSuggestionItem]
    model: str
    sources: list[dict[str, Any]] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class ShoppingSuggestionResult:
    """Validated single shopping product recommendation from POST /shopping/recommend."""

    product_id: int
    rationale: str
    match_reasons: list[str]
    compatibility_score: float


@dataclass(frozen=True, slots=True)
class AIShoppingRecommendationsResult:
    """Validated shopping recommendation envelope from POST /shopping/recommend."""

    recommendations: list[ShoppingSuggestionResult]
    model: str
    sources: list[dict[str, Any]] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class ShoppingDiscoveryConceptResult:
    """Validated single multi-store discovery concept from POST /shopping/discover."""

    title: str
    category: str
    recommended_colors: list[str]
    aesthetics: list[str]
    occasions: list[str]
    styling_explanation: str
    wardrobe_gap_explanation: str | None
    suggested_budget_min: int | None
    suggested_budget_max: int | None
    suggested_currency: str
    search_keywords: str


@dataclass(frozen=True, slots=True)
class AIShoppingDiscoveryResult:
    """Validated shopping discovery envelope from POST /shopping/discover."""

    suggestions: list[ShoppingDiscoveryConceptResult]
    model: str
    sources: list[dict[str, Any]] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class ShoppingPlanConceptResult:
    """Validated shopping plan concept from POST /shopping/plan."""

    title: str
    category: str
    suggested_colors: list[str]
    priority: str
    occasions: list[str]
    styling_rationale: str
    versatility_note: str | None
    compatible_item_ids: list[int]
    search_keywords: str


@dataclass(frozen=True, slots=True)
class AIShoppingPlanResult:
    """Validated shopping plan envelope from POST /shopping/plan."""

    summary: str
    concepts: list[ShoppingPlanConceptResult]
    model: str
    sources: list[dict[str, Any]] = field(default_factory=list)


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

    def recommend_outfits(
        self,
        *,
        message: str,
        occasion: str | None,
        wardrobe_items: list[dict[str, Any]],
        style_preferences: list[str],
        preferred_colors: list[str],
        preferred_fabrics: list[str],
        comfort_constraints: list[str],
        verified_context: dict[str, Any],
        max_outfits: int = 3,
    ) -> AIOutfitRecommendationsResult: ...

    def recommend_shopping(
        self,
        *,
        occasion: str | None,
        wardrobe_items: list[dict[str, Any]],
        candidate_products: list[dict[str, Any]],
        style_preferences: list[str],
        preferred_brands: list[str],
        preferred_colors: list[str],
        preferred_fabrics: list[str],
        comfort_constraints: list[str],
        budget_min: int | None,
        budget_max: int | None,
        budget_currency: str,
        verified_context: dict[str, Any],
        max_recommendations: int = 6,
    ) -> AIShoppingRecommendationsResult: ...

    def discover_shopping(
        self,
        *,
        category: str | None,
        occasion: str | None,
        color: str | None,
        aesthetic: str | None,
        search_description: str | None,
        platform: str,
        wardrobe_items: list[dict[str, Any]],
        style_preferences: list[str],
        preferred_brands: list[str],
        preferred_colors: list[str],
        preferred_fabrics: list[str],
        comfort_constraints: list[str],
        budget_min: int | None,
        budget_max: int | None,
        budget_currency: str,
        verified_context: dict[str, Any],
        max_suggestions: int = 5,
    ) -> AIShoppingDiscoveryResult: ...

    def plan_shopping(
        self,
        *,
        mode: str,
        occasion: str | None,
        wardrobe_items: list[dict[str, Any]],
        anchor_items: list[dict[str, Any]],
        style_preferences: list[str],
        preferred_brands: list[str],
        preferred_colors: list[str],
        preferred_fabrics: list[str],
        comfort_constraints: list[str],
        budget_total: int | None,
        budget_currency: str,
        verified_context: dict[str, Any],
        max_concepts: int = 6,
    ) -> AIShoppingPlanResult: ...


def _bound_user_context(raw_context: dict[str, Any]) -> dict[str, Any]:
    """Ensure serialized user_context fits inside the AI service's 30,000-char limit."""
    encoded = json.dumps(raw_context, ensure_ascii=False, default=str)
    if len(encoded) <= MAX_AI_USER_CONTEXT_CHARS:
        return json.loads(encoded)

    trimmed = dict(raw_context)
    for shrink_key in (
        "matched_wardrobe_items",
        "relevant_existing_outfits",
        "body_proportion_preferences",
    ):
        if shrink_key in trimmed and isinstance(trimmed[shrink_key], list):
            items = list(trimmed[shrink_key])
            while (
                items
                and len(json.dumps(trimmed, ensure_ascii=False, default=str))
                > MAX_AI_USER_CONTEXT_CHARS
            ):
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


def _optional_str(value: object, *, max_len: int) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        return None
    clean = value.strip()
    return clean[:max_len] if clean else None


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
                source_title=_optional_str(item.get("source_title"), max_len=300),
                publisher=_optional_str(item.get("publisher"), max_len=200),
                source_license=_optional_str(item.get("source_license"), max_len=100),
                license_url=_optional_str(item.get("license_url"), max_len=500),
                accessed_at=_optional_str(item.get("accessed_at"), max_len=40),
                provenance_type=_optional_str(item.get("provenance_type"), max_len=60),
            )
        )
    return parsed


def _parse_shopping_suggestions(
    raw_items: Any,
    *,
    max_recommendations: int,
) -> list[ShoppingSuggestionResult]:
    if not isinstance(raw_items, list):
        raise AIProviderInvocationError("AI shopping service returned invalid recommendations payload.")
    if len(raw_items) > max_recommendations:
        raise AIProviderInvocationError(
            "AI shopping service returned more recommendations than requested."
        )

    parsed: list[ShoppingSuggestionResult] = []
    seen_ids: set[int] = set()
    for entry in raw_items:
        if not isinstance(entry, dict):
            raise AIProviderInvocationError("AI shopping suggestion must be a JSON object.")
        product_id = entry.get("product_id")
        rationale = entry.get("rationale")
        score = entry.get("compatibility_score")
        raw_reasons = entry.get("match_reasons", [])

        if isinstance(product_id, bool) or not isinstance(product_id, int) or product_id < 1:
            raise AIProviderInvocationError("AI shopping suggestion returned invalid product_id.")
        if product_id in seen_ids:
            raise AIProviderInvocationError("AI shopping suggestion repeated a product_id.")
        seen_ids.add(product_id)

        if not isinstance(rationale, str) or not rationale.strip():
            raise AIProviderInvocationError("AI shopping suggestion is missing a rationale.")
        if isinstance(score, bool) or not isinstance(score, (int, float)) or not (0.0 <= float(score) <= 1.0):
            raise AIProviderInvocationError("AI shopping suggestion returned an out-of-range score.")
        if not isinstance(raw_reasons, list) or len(raw_reasons) > 6 or any(not isinstance(r, str) for r in raw_reasons):
            raise AIProviderInvocationError("AI shopping suggestion returned invalid match_reasons.")

        reasons = [r.strip()[:120] for r in raw_reasons if r.strip()]
        parsed.append(
            ShoppingSuggestionResult(
                product_id=product_id,
                rationale=rationale.strip()[:700],
                match_reasons=reasons,
                compatibility_score=float(score),
            )
        )
    return parsed


def _parse_vision_items(raw_items: object) -> list[VisionClothingItemResult]:
    if raw_items is None:
        return []
    if not isinstance(raw_items, list):
        raise AIProviderInvocationError("AI vision service returned malformed items metadata.")

    parsed: list[VisionClothingItemResult] = []
    for entry in raw_items[:20]:
        if not isinstance(entry, dict):
            raise AIProviderInvocationError("AI vision service returned a non-object clothing item.")
        category = entry.get("category")
        if not isinstance(category, str) or not category.strip():
            raise AIProviderInvocationError("AI vision clothing item is missing category.")
        visible_color = entry.get("visible_color", "")
        pattern = entry.get("pattern", "")
        visible_details = entry.get("visible_details", "")
        if not all(isinstance(v, str) for v in (visible_color, pattern, visible_details)):
            raise AIProviderInvocationError("AI vision clothing item contains non-string attributes.")
        parsed.append(
            VisionClothingItemResult(
                category=category.strip()[:80],
                visible_color=visible_color.strip()[:100],
                pattern=pattern.strip()[:100],
                visible_details=visible_details.strip()[:300],
            )
        )
    return parsed


def _parse_shopping_suggestions(
    raw_items: Any,
    *,
    max_recommendations: int,
) -> list[ShoppingSuggestionResult]:
    if not isinstance(raw_items, list):
        raise AIProviderInvocationError("AI shopping service returned invalid recommendations payload.")
    if len(raw_items) > max_recommendations:
        raise AIProviderInvocationError(
            "AI shopping service returned more recommendations than requested."
        )

    parsed: list[ShoppingSuggestionResult] = []
    seen_ids: set[int] = set()
    for entry in raw_items:
        if not isinstance(entry, dict):
            raise AIProviderInvocationError("AI shopping suggestion must be a JSON object.")
        product_id = entry.get("product_id")
        rationale = entry.get("rationale")
        score = entry.get("compatibility_score")
        raw_reasons = entry.get("match_reasons", [])

        if isinstance(product_id, bool) or not isinstance(product_id, int) or product_id < 1:
            raise AIProviderInvocationError("AI shopping suggestion returned invalid product_id.")
        if product_id in seen_ids:
            raise AIProviderInvocationError("AI shopping suggestion repeated a product_id.")
        seen_ids.add(product_id)

        if not isinstance(rationale, str) or not rationale.strip():
            raise AIProviderInvocationError("AI shopping suggestion is missing a rationale.")
        if isinstance(score, bool) or not isinstance(score, (int, float)) or not (0.0 <= float(score) <= 1.0):
            raise AIProviderInvocationError("AI shopping suggestion returned an out-of-range score.")
        if not isinstance(raw_reasons, list) or len(raw_reasons) > 6 or any(not isinstance(r, str) for r in raw_reasons):
            raise AIProviderInvocationError("AI shopping suggestion returned invalid match_reasons.")

        reasons = [r.strip()[:120] for r in raw_reasons if r.strip()]
        parsed.append(
            ShoppingSuggestionResult(
                product_id=product_id,
                rationale=rationale.strip()[:700],
                match_reasons=reasons,
                compatibility_score=float(score),
            )
        )
    return parsed


def _parse_uncertainties(raw_uncertainties: object) -> list[str]:
    if raw_uncertainties is None:
        return []
    if not isinstance(raw_uncertainties, list):
        raise AIProviderInvocationError("AI vision service returned malformed uncertainties.")
    cleaned: list[str] = []
    for entry in raw_uncertainties[:10]:
        if not isinstance(entry, str):
            raise AIProviderInvocationError("AI vision service uncertainty entries must be strings.")
        text = entry.strip()
        if text:
            cleaned.append(text[:300])
    return cleaned


def _parse_outfit_suggestions(
    raw_outfits: object,
    *,
    max_outfits: int,
) -> list[OutfitSuggestionItem]:
    if not isinstance(raw_outfits, list):
        raise AIProviderInvocationError("AI recommendation service returned invalid outfits payload.")
    if len(raw_outfits) > max_outfits:
        raise AIProviderInvocationError("AI recommendation service returned more outfits than requested.")

    parsed: list[OutfitSuggestionItem] = []
    for entry in raw_outfits:
        if not isinstance(entry, dict):
            raise AIProviderInvocationError("AI outfit suggestion must be a JSON object.")
        raw_ids = entry.get("item_ids")
        rationale = entry.get("rationale")
        score = entry.get("compatibility_score")
        raw_caveats = entry.get("caveats", [])

        if (
            not isinstance(raw_ids, list)
            or not (1 <= len(raw_ids) <= 8)
            or any(isinstance(i, bool) or not isinstance(i, int) or i < 1 for i in raw_ids)
            or len(set(raw_ids)) != len(raw_ids)
        ):
            raise AIProviderInvocationError("AI outfit suggestion returned invalid item_ids.")
        if not isinstance(rationale, str) or not rationale.strip():
            raise AIProviderInvocationError("AI outfit suggestion is missing a rationale.")
        if isinstance(score, bool) or not isinstance(score, (int, float)) or not (0.0 <= float(score) <= 1.0):
            raise AIProviderInvocationError("AI outfit suggestion returned an out-of-range score.")
        if not isinstance(raw_caveats, list) or len(raw_caveats) > 5 or any(not isinstance(c, str) for c in raw_caveats):
            raise AIProviderInvocationError("AI outfit suggestion returned invalid caveats.")

        caveats = [c.strip()[:300] for c in raw_caveats if c.strip()]
        parsed.append(
            OutfitSuggestionItem(
                item_ids=list(raw_ids),
                rationale=rationale.strip()[:700],
                compatibility_score=float(score),
                caveats=caveats,
            )
        )
    return parsed


def _parse_shopping_suggestions(
    raw_items: Any,
    *,
    max_recommendations: int,
) -> list[ShoppingSuggestionResult]:
    if not isinstance(raw_items, list):
        raise AIProviderInvocationError("AI shopping service returned invalid recommendations payload.")
    if len(raw_items) > max_recommendations:
        raise AIProviderInvocationError(
            "AI shopping service returned more recommendations than requested."
        )

    parsed: list[ShoppingSuggestionResult] = []
    seen_ids: set[int] = set()
    for entry in raw_items:
        if not isinstance(entry, dict):
            raise AIProviderInvocationError("AI shopping suggestion must be a JSON object.")
        product_id = entry.get("product_id")
        rationale = entry.get("rationale")
        score = entry.get("compatibility_score")
        raw_reasons = entry.get("match_reasons", [])

        if isinstance(product_id, bool) or not isinstance(product_id, int) or product_id < 1:
            raise AIProviderInvocationError("AI shopping suggestion returned invalid product_id.")
        if product_id in seen_ids:
            raise AIProviderInvocationError("AI shopping suggestion repeated a product_id.")
        seen_ids.add(product_id)

        if not isinstance(rationale, str) or not rationale.strip():
            raise AIProviderInvocationError("AI shopping suggestion is missing a rationale.")
        if isinstance(score, bool) or not isinstance(score, (int, float)) or not (0.0 <= float(score) <= 1.0):
            raise AIProviderInvocationError("AI shopping suggestion returned an out-of-range score.")
        if not isinstance(raw_reasons, list) or len(raw_reasons) > 6 or any(not isinstance(r, str) for r in raw_reasons):
            raise AIProviderInvocationError("AI shopping suggestion returned invalid match_reasons.")

        reasons = [r.strip()[:120] for r in raw_reasons if r.strip()]
        parsed.append(
            ShoppingSuggestionResult(
                product_id=product_id,
                rationale=rationale.strip()[:700],
                match_reasons=reasons,
                compatibility_score=float(score),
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
        items = _parse_vision_items(body.get("items"))
        uncertainties = _parse_uncertainties(body.get("uncertainties"))
        return VisionAnalysisResult(
            description=description.strip()[:2000],
            model=model.strip(),
            items=items,
            uncertainties=uncertainties,
        )

    def recommend_outfits(
        self,
        *,
        message: str,
        occasion: str | None,
        wardrobe_items: list[dict[str, Any]],
        style_preferences: list[str],
        preferred_colors: list[str],
        preferred_fabrics: list[str],
        comfort_constraints: list[str],
        verified_context: dict[str, Any],
        max_outfits: int = 3,
    ) -> AIOutfitRecommendationsResult:
        """Invoke POST /recommendations/outfits on the standalone AI service."""
        bounded_count = min(max(int(max_outfits), 1), 3)
        bounded_wardrobe = list(wardrobe_items[:100])
        clean_verified = dict(verified_context)
        if len(str(clean_verified)) > MAX_AI_VERIFIED_CONTEXT_CHARS:
            clean_verified = {"season": clean_verified.get("season")}

        payload: dict[str, Any] = {
            "message": message.strip()[:MAX_AI_MESSAGE_CHARS] or "Recommend outfits from my wardrobe.",
            "occasion": occasion.strip()[:100] if occasion and occasion.strip() else None,
            "wardrobe_items": bounded_wardrobe,
            "style_preferences": [s.strip()[:100] for s in style_preferences if s and s.strip()][:20],
            "preferred_colors": [c.strip()[:60] for c in preferred_colors if c and c.strip()][:20],
            "preferred_fabrics": [f.strip()[:60] for f in preferred_fabrics if f and f.strip()][:20],
            "comfort_constraints": [c.strip()[:160] for c in comfort_constraints if c and c.strip()][:20],
            "verified_context": clean_verified,
            "max_outfits": bounded_count,
        }

        while (
            len(payload["wardrobe_items"]) > 1
            and len(str(payload)) > MAX_AI_RECOMMENDATION_PAYLOAD_CHARS
        ):
            payload["wardrobe_items"].pop()

        body = self._post_json("/recommendations/outfits", payload)
        model = body.get("model")
        if not isinstance(model, str) or not model.strip():
            raise AIProviderInvocationError("AI recommendation service returned a missing model.")
        outfits = _parse_outfit_suggestions(body.get("outfits"), max_outfits=bounded_count)
        raw_sources = body.get("sources")
        if raw_sources is None:
            raw_sources = []
        if not isinstance(raw_sources, list) or any(not isinstance(s, dict) for s in raw_sources):
            raise AIProviderInvocationError("AI recommendation service returned malformed sources.")
        return AIOutfitRecommendationsResult(
            outfits=outfits,
            model=model.strip(),
            sources=list(raw_sources),
        )

    def recommend_shopping(
        self,
        *,
        occasion: str | None,
        wardrobe_items: list[dict[str, Any]],
        candidate_products: list[dict[str, Any]],
        style_preferences: list[str],
        preferred_brands: list[str],
        preferred_colors: list[str],
        preferred_fabrics: list[str],
        comfort_constraints: list[str],
        budget_min: int | None,
        budget_max: int | None,
        budget_currency: str,
        verified_context: dict[str, Any],
        max_recommendations: int = 6,
    ) -> AIShoppingRecommendationsResult:
        """Invoke POST /shopping/recommend on the standalone AI service."""
        bounded_count = min(max(int(max_recommendations), 1), 6)
        bounded_wardrobe = list(wardrobe_items[:100])
        bounded_candidates = list(candidate_products[:50])
        clean_verified = dict(verified_context)
        if len(str(clean_verified)) > MAX_AI_VERIFIED_CONTEXT_CHARS:
            clean_verified = {}

        payload: dict[str, Any] = {
            "occasion": occasion.strip()[:100] if occasion and occasion.strip() else None,
            "wardrobe_items": bounded_wardrobe,
            "candidate_products": bounded_candidates,
            "style_preferences": [s.strip()[:100] for s in style_preferences if s and s.strip()][:20],
            "preferred_brands": [b.strip()[:100] for b in preferred_brands if b and b.strip()][:20],
            "preferred_colors": [c.strip()[:60] for c in preferred_colors if c and c.strip()][:20],
            "preferred_fabrics": [f.strip()[:60] for f in preferred_fabrics if f and f.strip()][:20],
            "comfort_constraints": [c.strip()[:160] for c in comfort_constraints if c and c.strip()][:20],
            "budget_min": budget_min,
            "budget_max": budget_max,
            "budget_currency": (budget_currency or "INR").strip().upper()[:3] or "INR",
            "verified_context": clean_verified,
            "max_recommendations": bounded_count,
        }

        while (
            len(payload["wardrobe_items"]) > 0
            and len(str(payload)) > 34000
        ):
            payload["wardrobe_items"].pop()

        body = self._post_json("/shopping/recommend", payload)
        model = body.get("model")
        if not isinstance(model, str) or not model.strip():
            raise AIProviderInvocationError("AI shopping service returned a missing model.")
        recommendations = _parse_shopping_suggestions(
            body.get("recommendations"),
            max_recommendations=bounded_count,
        )
        raw_sources = body.get("sources")
        if raw_sources is None:
            raw_sources = []
        if not isinstance(raw_sources, list) or any(not isinstance(s, dict) for s in raw_sources):
            raise AIProviderInvocationError("AI shopping service returned malformed sources.")
        return AIShoppingRecommendationsResult(
            recommendations=recommendations,
            model=model.strip(),
            sources=list(raw_sources),
        )

    def discover_shopping(
        self,
        *,
        category: str | None,
        occasion: str | None,
        color: str | None,
        aesthetic: str | None,
        search_description: str | None,
        platform: str,
        wardrobe_items: list[dict[str, Any]],
        style_preferences: list[str],
        preferred_brands: list[str],
        preferred_colors: list[str],
        preferred_fabrics: list[str],
        comfort_constraints: list[str],
        budget_min: int | None,
        budget_max: int | None,
        budget_currency: str,
        verified_context: dict[str, Any],
        max_suggestions: int = 5,
    ) -> AIShoppingDiscoveryResult:
        """Invoke POST /shopping/discover on the standalone AI service."""
        bounded_count = min(max(int(max_suggestions), 4), 6)
        clean_verified = dict(verified_context)
        if len(str(clean_verified)) > MAX_AI_VERIFIED_CONTEXT_CHARS:
            clean_verified = {}

        payload: dict[str, Any] = {
            "category": category.strip()[:80] if category and category.strip() else None,
            "occasion": occasion.strip()[:100] if occasion and occasion.strip() else None,
            "color": color.strip()[:60] if color and color.strip() else None,
            "aesthetic": aesthetic.strip()[:100] if aesthetic and aesthetic.strip() else None,
            "search_description": (
                search_description.strip()[:250]
                if search_description and search_description.strip()
                else None
            ),
            "platform": platform if platform in {"all", "amazon_india", "myntra", "ajio"} else "all",
            "wardrobe_items": list(wardrobe_items[:100]),
            "style_preferences": [s.strip()[:100] for s in style_preferences if s and s.strip()][:20],
            "preferred_brands": [b.strip()[:100] for b in preferred_brands if b and b.strip()][:20],
            "preferred_colors": [c.strip()[:60] for c in preferred_colors if c and c.strip()][:20],
            "preferred_fabrics": [f.strip()[:60] for f in preferred_fabrics if f and f.strip()][:20],
            "comfort_constraints": [c.strip()[:160] for c in comfort_constraints if c and c.strip()][:20],
            "budget_min": budget_min,
            "budget_max": budget_max,
            "budget_currency": (budget_currency or "INR").strip().upper()[:3] or "INR",
            "verified_context": clean_verified,
            "max_suggestions": bounded_count,
        }

        while len(payload["wardrobe_items"]) > 0 and len(str(payload)) > 34000:
            payload["wardrobe_items"].pop()

        body = self._post_json("/shopping/discover", payload)
        model = body.get("model")
        if not isinstance(model, str) or not model.strip():
            raise AIProviderInvocationError("AI shopping discovery service returned a missing model.")
        raw_suggestions = body.get("suggestions")
        if not isinstance(raw_suggestions, list) or not raw_suggestions:
            raise AIProviderInvocationError("AI shopping discovery service returned empty suggestions.")

        parsed: list[ShoppingDiscoveryConceptResult] = []
        for entry in raw_suggestions[:bounded_count]:
            if not isinstance(entry, dict):
                raise AIProviderInvocationError("AI shopping discovery suggestion must be a JSON object.")
            title = entry.get("title")
            cat = entry.get("category")
            explanation = entry.get("styling_explanation")
            keywords = entry.get("search_keywords")
            if (
                not isinstance(title, str)
                or not title.strip()
                or not isinstance(cat, str)
                or not cat.strip()
                or not isinstance(explanation, str)
                or not explanation.strip()
                or not isinstance(keywords, str)
                or not keywords.strip()
            ):
                raise AIProviderInvocationError("AI shopping discovery suggestion missed required fields.")

            b_min = entry.get("suggested_budget_min")
            b_max = entry.get("suggested_budget_max")
            parsed.append(
                ShoppingDiscoveryConceptResult(
                    title=title.strip()[:160],
                    category=cat.strip()[:80],
                    recommended_colors=[
                        str(c).strip()[:50]
                        for c in (entry.get("recommended_colors") or [])
                        if isinstance(c, str) and c.strip()
                    ][:5],
                    aesthetics=[
                        str(a).strip()[:60]
                        for a in (entry.get("aesthetics") or [])
                        if isinstance(a, str) and a.strip()
                    ][:4],
                    occasions=[
                        str(o).strip()[:60]
                        for o in (entry.get("occasions") or [])
                        if isinstance(o, str) and o.strip()
                    ][:4],
                    styling_explanation=explanation.strip()[:600],
                    wardrobe_gap_explanation=(
                        str(entry["wardrobe_gap_explanation"]).strip()[:350]
                        if isinstance(entry.get("wardrobe_gap_explanation"), str)
                        and entry["wardrobe_gap_explanation"].strip()
                        else None
                    ),
                    suggested_budget_min=b_min if isinstance(b_min, int) and not isinstance(b_min, bool) and b_min >= 0 else None,
                    suggested_budget_max=b_max if isinstance(b_max, int) and not isinstance(b_max, bool) and b_max >= 0 else None,
                    suggested_currency=str(entry.get("suggested_currency") or "INR").strip().upper()[:3] or "INR",
                    search_keywords=keywords.strip()[:120],
                )
            )

        raw_sources = body.get("sources")
        if raw_sources is None:
            raw_sources = []
        if not isinstance(raw_sources, list) or any(not isinstance(s, dict) for s in raw_sources):
            raise AIProviderInvocationError("AI shopping discovery service returned malformed sources.")
        return AIShoppingDiscoveryResult(
            suggestions=parsed,
            model=model.strip(),
            sources=list(raw_sources),
        )

    def plan_shopping(
        self,
        *,
        mode: str,
        occasion: str | None,
        wardrobe_items: list[dict[str, Any]],
        anchor_items: list[dict[str, Any]],
        style_preferences: list[str],
        preferred_brands: list[str],
        preferred_colors: list[str],
        preferred_fabrics: list[str],
        comfort_constraints: list[str],
        budget_total: int | None,
        budget_currency: str,
        verified_context: dict[str, Any],
        max_concepts: int = 6,
    ) -> AIShoppingPlanResult:
        """Invoke POST /shopping/plan on the standalone AI service."""
        bounded_count = min(max(int(max_concepts), 2), 8)
        clean_verified = dict(verified_context)
        if len(str(clean_verified)) > 9500:
            clean_verified = {}

        payload: dict[str, Any] = {
            "mode": mode
            if mode in {"comprehensive", "gap_analysis", "shop_the_outfit", "budget_plan", "capsule"}
            else "comprehensive",
            "occasion": occasion.strip()[:100] if occasion and occasion.strip() else None,
            "wardrobe_items": list(wardrobe_items[:100]),
            "anchor_items": list(anchor_items[:12]),
            "style_preferences": [s.strip()[:100] for s in style_preferences if s and s.strip()][:20],
            "preferred_brands": [b.strip()[:100] for b in preferred_brands if b and b.strip()][:20],
            "preferred_colors": [c.strip()[:60] for c in preferred_colors if c and c.strip()][:20],
            "preferred_fabrics": [f.strip()[:60] for f in preferred_fabrics if f and f.strip()][:20],
            "comfort_constraints": [c.strip()[:160] for c in comfort_constraints if c and c.strip()][:20],
            "budget_total": budget_total,
            "budget_currency": (budget_currency or "INR").strip().upper()[:3] or "INR",
            "verified_context": clean_verified,
            "max_concepts": bounded_count,
        }

        while len(payload["wardrobe_items"]) > 0 and len(str(payload)) > 35000:
            payload["wardrobe_items"].pop()

        body = self._post_json("/shopping/plan", payload)
        model = body.get("model")
        summary = body.get("summary")
        if not isinstance(model, str) or not model.strip():
            raise AIProviderInvocationError("AI shopping planner returned a missing model.")
        if not isinstance(summary, str) or not summary.strip():
            raise AIProviderInvocationError("AI shopping planner returned a missing summary.")
        raw_concepts = body.get("concepts")
        if not isinstance(raw_concepts, list) or not raw_concepts:
            raise AIProviderInvocationError("AI shopping planner returned empty concepts.")

        parsed: list[ShoppingPlanConceptResult] = []
        for entry in raw_concepts[:bounded_count]:
            if not isinstance(entry, dict):
                raise AIProviderInvocationError("AI shopping concept must be a JSON object.")
            title = entry.get("title")
            cat = entry.get("category")
            rationale = entry.get("styling_rationale")
            keywords = entry.get("search_keywords")
            if (
                not isinstance(title, str)
                or not title.strip()
                or not isinstance(cat, str)
                or not cat.strip()
                or not isinstance(rationale, str)
                or not rationale.strip()
                or not isinstance(keywords, str)
                or not keywords.strip()
            ):
                raise AIProviderInvocationError("AI shopping concept missed required fields.")

            priority = str(entry.get("priority") or "medium").strip().lower()
            if priority not in {"high", "medium", "low"}:
                priority = "medium"

            raw_cids = entry.get("compatible_item_ids") or []
            cids = [
                cid
                for cid in raw_cids
                if isinstance(cid, int) and not isinstance(cid, bool) and cid >= 1
            ][:20]
            parsed.append(
                ShoppingPlanConceptResult(
                    title=title.strip()[:160],
                    category=cat.strip().lower()[:80],
                    suggested_colors=[
                        str(c).strip()[:50]
                        for c in (entry.get("suggested_colors") or [])
                        if isinstance(c, str) and c.strip()
                    ][:4],
                    priority=priority,
                    occasions=[
                        str(o).strip()[:60]
                        for o in (entry.get("occasions") or [])
                        if isinstance(o, str) and o.strip()
                    ][:4],
                    styling_rationale=rationale.strip()[:600],
                    versatility_note=(
                        str(entry["versatility_note"]).strip()[:350]
                        if isinstance(entry.get("versatility_note"), str)
                        and entry["versatility_note"].strip()
                        else None
                    ),
                    compatible_item_ids=cids,
                    search_keywords=keywords.strip()[:120],
                )
            )

        raw_sources = body.get("sources")
        if raw_sources is None:
            raw_sources = []
        if not isinstance(raw_sources, list) or any(not isinstance(s, dict) for s in raw_sources):
            raise AIProviderInvocationError("AI shopping planner returned malformed sources.")
        return AIShoppingPlanResult(
            summary=summary.strip()[:500],
            concepts=parsed,
            model=model.strip(),
            sources=list(raw_sources),
        )


def get_ai_service_client() -> StandaloneAIServiceClient:
    """Build the default standalone AI service HTTP client from runtime settings."""
    return StandaloneAIServiceClient()
