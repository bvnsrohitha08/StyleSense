"""Internal image-to-text endpoint powered by Qwen vision on GroqCloud."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.llm.groq_client import AIConfigurationError
from app.schemas.vision import VisionAnalyzeRequest, VisionAnalyzeResponse
from app.security.service_auth import require_ai_service_secret
from app.services.vision_service import VisionProviderError, analyze_image

router = APIRouter(prefix="/vision", tags=["Image understanding"])


@router.post(
    "/analyze",
    response_model=VisionAnalyzeResponse,
    dependencies=[Depends(require_ai_service_secret)],
)
def analyze(request: VisionAnalyzeRequest) -> VisionAnalyzeResponse:
    try:
        description, model = analyze_image(request.prompt, request.image_url)
    except AIConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI provider is not configured",
        ) from exc
    except VisionProviderError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI vision provider is temporarily unavailable",
        ) from exc
    return VisionAnalyzeResponse(description=description, model=model)
