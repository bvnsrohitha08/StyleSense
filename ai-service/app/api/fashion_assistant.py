"""Private AI-service routes for generative fashion assistance."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.llm.groq_client import AIConfigurationError
from app.schemas.chat import FashionChatRequest, FashionChatResponse
from app.security.service_auth import require_ai_service_secret
from app.services.fashion_chat_service import AIProviderError, generate_fashion_reply

router = APIRouter(prefix="/assistant", tags=["AI assistant"])


@router.post(
    "/chat",
    response_model=FashionChatResponse,
    dependencies=[Depends(require_ai_service_secret)],
)
def chat(request: FashionChatRequest) -> FashionChatResponse:
    try:
        reply, model, sources = generate_fashion_reply(request)
    except AIConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI provider is not configured",
        ) from exc
    except AIProviderError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI provider is temporarily unavailable",
        ) from exc
    return FashionChatResponse(reply=reply, model=model, sources=sources)
