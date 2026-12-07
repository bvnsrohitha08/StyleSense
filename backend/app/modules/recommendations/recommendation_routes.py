"""FastAPI routes for outfit recommendations and feedback."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Path, Query, status
from sqlalchemy.orm import Session

from app.dependencies import get_current_active_user, get_db
from app.modules.auth.models import User
from app.modules.recommendations.recommendation_controller import (
    delete_recommendation_controller,
    generate_recommendations_controller,
    get_feedback_controller,
    get_recommendation_controller,
    list_recommendations_controller,
    submit_feedback_controller,
    update_recommendation_controller,
)
from app.modules.recommendations.recommendation_validation import (
    OutfitFeedbackResponse,
    RecommendationFeedbackRequest,
    RecommendationGenerateRequest,
    RecommendationGenerationResponse,
    RecommendationResponse,
    RecommendationUpdateRequest,
)
from app.schemas.common import MessageResponse, PaginatedResponse

router = APIRouter(prefix="/recommendations", tags=["Recommendations"])


@router.post(
    "/generate",
    response_model=RecommendationGenerationResponse,
    status_code=status.HTTP_200_OK,
)
def generate_my_recommendations(
    payload: RecommendationGenerateRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> RecommendationGenerationResponse:
    """Generate personalized AI or rule-based outfit recommendations from the user's wardrobe."""
    return generate_recommendations_controller(db, current_user.id, payload)


@router.get(
    "",
    response_model=PaginatedResponse[RecommendationResponse],
    status_code=status.HTTP_200_OK,
)
def list_my_recommendations(
    saved_only: bool = Query(default=False),
    occasion: str | None = Query(default=None, max_length=100),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[RecommendationResponse]:
    """List outfit recommendations belonging strictly to the authenticated user."""
    return list_recommendations_controller(
        db,
        current_user.id,
        saved_only=saved_only,
        occasion=occasion,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/{outfit_id}",
    response_model=RecommendationResponse,
    status_code=status.HTTP_200_OK,
)
def get_my_recommendation(
    outfit_id: int = Path(..., ge=1),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> RecommendationResponse:
    """Retrieve full details for a single owned outfit recommendation."""
    return get_recommendation_controller(db, current_user.id, outfit_id)


@router.patch(
    "/{outfit_id}",
    response_model=RecommendationResponse,
    status_code=status.HTTP_200_OK,
)
def update_my_recommendation(
    payload: RecommendationUpdateRequest,
    outfit_id: int = Path(..., ge=1),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> RecommendationResponse:
    """Update name, occasion, or saved status of an owned recommendation."""
    return update_recommendation_controller(db, current_user.id, outfit_id, payload)


@router.delete(
    "/{outfit_id}",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
)
def delete_my_recommendation(
    outfit_id: int = Path(..., ge=1),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Delete an owned outfit recommendation."""
    return delete_recommendation_controller(db, current_user.id, outfit_id)


@router.post(
    "/{outfit_id}/feedback",
    response_model=OutfitFeedbackResponse,
    status_code=status.HTTP_200_OK,
)
def submit_my_recommendation_feedback(
    payload: RecommendationFeedbackRequest,
    outfit_id: int = Path(..., ge=1),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> OutfitFeedbackResponse:
    """Submit or update feedback on an owned outfit recommendation."""
    return submit_feedback_controller(db, current_user.id, outfit_id, payload)


@router.get(
    "/{outfit_id}/feedback",
    response_model=OutfitFeedbackResponse,
    status_code=status.HTTP_200_OK,
)
def get_my_recommendation_feedback(
    outfit_id: int = Path(..., ge=1),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> OutfitFeedbackResponse:
    """Retrieve feedback submitted for an owned outfit recommendation."""
    return get_feedback_controller(db, current_user.id, outfit_id)
