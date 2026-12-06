"""Fashion assistant endpoints consumed by the Flask backend."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.llm.model_registry import CHAT_MODEL
from app.schemas.chat import FashionChatRequest, FashionChatResponse
from app.security.service_auth import require_service_secret
from app.services.fashion_chat_service import generate_fashion_reply

router = APIRouter(prefix="/assistant", tags=["assistant"])


@router.post(
    "/chat",
    response_model=FashionChatResponse,
    dependencies=[Depends(require_service_secret)],
)
def chat(request: FashionChatRequest) -> FashionChatResponse:
    try:
        reply = generate_fashion_reply(request)
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The AI provider did not return a usable response",
        ) from exc

    return FashionChatResponse(reply=reply, model=CHAT_MODEL)
