"""Internal wardrobe recommendation endpoint; persistence remains in backend."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.llm.groq_client import AIConfigurationError
from app.schemas.recommendations import OutfitRecommendationRequest, OutfitRecommendationResponse
from app.security.service_auth import require_ai_service_secret
from app.services.outfit_recommendation_service import (
    OutfitRecommendationError,
    recommend_outfits,
)

router = APIRouter(prefix="/recommendations", tags=["Outfit recommendations"])


@router.post(
    "/outfits",
    response_model=OutfitRecommendationResponse,
    dependencies=[Depends(require_ai_service_secret)],
)
def generate_outfits(request: OutfitRecommendationRequest) -> OutfitRecommendationResponse:
    try:
        return recommend_outfits(request)
    except AIConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI provider is not configured",
        ) from exc
    except OutfitRecommendationError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI outfit recommendation is temporarily unavailable",
        ) from exc
