"""Internal personalized shopping recommendation endpoint; persistence remains in backend."""

from functools import partial

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.llm.groq_client import AIConfigurationError
from app.llm.model_registry import CHAT_MODEL
from app.schemas.shopping import (
    ShoppingDiscoveryRequest,
    ShoppingDiscoveryResponse,
    ShoppingPlanRequest,
    ShoppingPlanResponse,
    ShoppingRecommendationRequest,
    ShoppingRecommendationResponse,
)
from app.security.service_auth import require_ai_service_secret
from app.services.shopping_service import (
    ShoppingRecommendationError,
    discover_shopping_concepts,
    plan_shopping_concepts,
    recommend_shopping,
)

router = APIRouter(prefix="/shopping", tags=["Shopping recommendations"])


@router.post(
    "/recommend",
    response_model=ShoppingRecommendationResponse,
    dependencies=[Depends(require_ai_service_secret)],
)
def generate_shopping_recommendations(
    request: ShoppingRecommendationRequest,
    http_request: Request,
) -> ShoppingRecommendationResponse:
    try:
        record = http_request.app.state.record_provider_metrics
        return recommend_shopping(
            request,
            metrics_callback=partial(record, "shopping_recommendation", CHAT_MODEL),
        )
    except AIConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI provider is not configured",
        ) from exc
    except ShoppingRecommendationError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI shopping recommendation is temporarily unavailable",
        ) from exc


@router.post(
    "/discover",
    response_model=ShoppingDiscoveryResponse,
    dependencies=[Depends(require_ai_service_secret)],
)
def generate_shopping_discovery(
    request: ShoppingDiscoveryRequest,
    http_request: Request,
) -> ShoppingDiscoveryResponse:
    try:
        record = http_request.app.state.record_provider_metrics
        return discover_shopping_concepts(
            request,
            metrics_callback=partial(record, "shopping_discovery", CHAT_MODEL),
        )
    except AIConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI provider is not configured",
        ) from exc
    except ShoppingRecommendationError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI shopping discovery is temporarily unavailable",
        ) from exc


@router.post(
    "/plan",
    response_model=ShoppingPlanResponse,
    dependencies=[Depends(require_ai_service_secret)],
)
def generate_shopping_plan(
    request: ShoppingPlanRequest,
    http_request: Request,
) -> ShoppingPlanResponse:
    try:
        record = http_request.app.state.record_provider_metrics
        return plan_shopping_concepts(
            request,
            metrics_callback=partial(record, "shopping_plan", CHAT_MODEL),
        )
    except AIConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI provider is not configured",
        ) from exc
    except ShoppingRecommendationError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI shopping planning is temporarily unavailable",
        ) from exc
