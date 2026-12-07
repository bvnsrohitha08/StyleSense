"""FastAPI routes for the AI Fashion Assistant and RAG conversations."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Path, Query, status
from sqlalchemy.orm import Session

from app.dependencies import get_current_active_user, get_db
from app.modules.assistant.assistant_controller import (
    chat_controller,
    create_conversation_controller,
    delete_conversation_controller,
    get_conversation_controller,
    list_conversations_controller,
    send_message_controller,
    update_conversation_controller,
)
from app.modules.assistant.assistant_validation import (
    AssistantChatRequest,
    AssistantChatTurnResponse,
    AssistantMessageRequest,
    ConversationCreateRequest,
    ConversationDetailResponse,
    ConversationResponse,
    ConversationUpdateRequest,
)
from app.modules.auth.models import User
from app.schemas.common import MessageResponse, PaginatedResponse

router = APIRouter(prefix="/assistant", tags=["AI Assistant"])


@router.post(
    "/chat",
    response_model=AssistantChatTurnResponse,
    status_code=status.HTTP_200_OK,
)
def chat_with_assistant(
    payload: AssistantChatRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> AssistantChatTurnResponse:
    """Send a fashion question (starts a conversation if conversation_id is omitted)."""
    return chat_controller(db, current_user.id, payload)


@router.post(
    "/conversations",
    response_model=ConversationResponse,
    status_code=status.HTTP_201_CREATED,
)
def start_conversation(
    payload: ConversationCreateRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> ConversationResponse:
    """Start a new fashion assistant conversation owned by the authenticated user."""
    return create_conversation_controller(db, current_user.id, payload)


@router.get(
    "/conversations",
    response_model=PaginatedResponse[ConversationResponse],
    status_code=status.HTTP_200_OK,
)
def list_my_conversations(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[ConversationResponse]:
    """List conversations belonging strictly to the authenticated user."""
    return list_conversations_controller(db, current_user.id, limit=limit, offset=offset)


@router.get(
    "/conversations/{conversation_id}",
    response_model=ConversationDetailResponse,
    status_code=status.HTTP_200_OK,
)
def get_my_conversation(
    conversation_id: int = Path(..., ge=1),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> ConversationDetailResponse:
    """Retrieve an owned conversation and its chronological messages."""
    return get_conversation_controller(
        db,
        current_user.id,
        conversation_id,
        limit=limit,
        offset=offset,
    )


@router.patch(
    "/conversations/{conversation_id}",
    response_model=ConversationResponse,
    status_code=status.HTTP_200_OK,
)
def update_my_conversation(
    payload: ConversationUpdateRequest,
    conversation_id: int = Path(..., ge=1),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> ConversationResponse:
    """Rename an owned conversation."""
    return update_conversation_controller(db, current_user.id, conversation_id, payload)


@router.delete(
    "/conversations/{conversation_id}",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
)
def delete_my_conversation(
    conversation_id: int = Path(..., ge=1),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Delete an owned conversation and its messages."""
    return delete_conversation_controller(db, current_user.id, conversation_id)


@router.post(
    "/conversations/{conversation_id}/messages",
    response_model=AssistantChatTurnResponse,
    status_code=status.HTTP_200_OK,
)
def send_conversation_message(
    payload: AssistantMessageRequest,
    conversation_id: int = Path(..., ge=1),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> AssistantChatTurnResponse:
    """Send a message inside an owned conversation and receive an assistant reply."""
    return send_message_controller(db, current_user.id, conversation_id, payload)
