"""Controller handlers for outfit recommendations and feedback endpoints."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.modules.recommendations.models import Outfit, OutfitFeedback
from app.modules.recommendations.recommendation_service import (
    delete_user_recommendation,
    extract_season_from_reasoning,
    generate_recommendations,
    get_recommendation_feedback,
    get_user_recommendation,
    infer_feedback_type,
    list_user_recommendations,
    strip_season_prefix,
    submit_recommendation_feedback,
    update_user_recommendation,
)
from app.modules.recommendations.recommendation_validation import (
    OutfitFeedbackResponse,
    RecommendationFeedbackRequest,
    RecommendationGenerateRequest,
    RecommendationGenerationResponse,
    RecommendationResponse,
    RecommendationUpdateRequest,
)
from app.schemas.common import ClothingItemResponse, MessageResponse, PaginatedResponse


def _serialize_feedback(
    feedback: OutfitFeedback,
    *,
    is_saved: bool,
) -> OutfitFeedbackResponse:
    return OutfitFeedbackResponse(
        id=feedback.id,
        outfit_id=feedback.outfit_id,
        rating=feedback.rating,
        feedback_type=infer_feedback_type(feedback.rating, is_saved=is_saved),
        comments=feedback.comments,
        created_at=feedback.created_at,
        updated_at=feedback.updated_at,
    )


def _serialize_recommendation(
    outfit: Outfit,
    *,
    compatibility_score: float | None = None,
    caveats: list[str] | None = None,
) -> RecommendationResponse:
    items = [
        ClothingItemResponse.model_validate(oi.clothing_item)
        for oi in outfit.outfit_items
        if oi.clothing_item is not None
    ]
    user_feedback = next(
        (fb for fb in outfit.feedbacks if fb.user_id == outfit.user_id),
        None,
    )
    season = extract_season_from_reasoning(outfit.ai_reasoning)
    explanation = strip_season_prefix(outfit.ai_reasoning)
    description_names = ", ".join(item.name for item in items)
    description = (
        f"Outfit combining {description_names}"
        if description_names
        else outfit.name
    )

    return RecommendationResponse(
        id=outfit.id,
        name=outfit.name,
        occasion=outfit.occasion,
        season=season,
        description=description,
        explanation=explanation,
        compatibility_score=compatibility_score,
        caveats=list(caveats or []),
        is_saved=outfit.is_saved,
        items=items,
        feedback=(
            _serialize_feedback(user_feedback, is_saved=outfit.is_saved)
            if user_feedback is not None
            else None
        ),
        created_at=outfit.created_at,
        updated_at=outfit.updated_at,
    )


def generate_recommendations_controller(
    db: Session,
    user_id: int,
    payload: RecommendationGenerateRequest,
) -> RecommendationGenerationResponse:
    result = generate_recommendations(db, user_id, payload)
    meta_map = result.metadata_by_outfit_id or {}
    serialized = []
    for outfit in result.outfits:
        score, caveats = meta_map.get(outfit.id, (None, []))
        serialized.append(
            _serialize_recommendation(
                outfit,
                compatibility_score=score,
                caveats=caveats,
            )
        )
    return RecommendationGenerationResponse(
        items=serialized,
        count=len(serialized),
        generation_mode=result.generation_mode,
        model=result.model,
        sources=list(result.sources or []),
        fallback_reason=result.fallback_reason,
        message=result.message,
    )


def list_recommendations_controller(
    db: Session,
    user_id: int,
    *,
    saved_only: bool,
    occasion: str | None,
    limit: int,
    offset: int,
) -> PaginatedResponse[RecommendationResponse]:
    outfits = list_user_recommendations(
        db,
        user_id,
        saved_only=saved_only,
        occasion=occasion,
        limit=limit,
        offset=offset,
    )
    items = [_serialize_recommendation(outfit) for outfit in outfits]
    return PaginatedResponse(items=items, limit=limit, offset=offset, count=len(items))


def get_recommendation_controller(
    db: Session,
    user_id: int,
    outfit_id: int,
) -> RecommendationResponse:
    outfit = get_user_recommendation(db, user_id, outfit_id)
    return _serialize_recommendation(outfit)


def update_recommendation_controller(
    db: Session,
    user_id: int,
    outfit_id: int,
    payload: RecommendationUpdateRequest,
) -> RecommendationResponse:
    outfit = update_user_recommendation(db, user_id, outfit_id, payload)
    return _serialize_recommendation(outfit)


def delete_recommendation_controller(
    db: Session,
    user_id: int,
    outfit_id: int,
) -> MessageResponse:
    delete_user_recommendation(db, user_id, outfit_id)
    return MessageResponse(message="Recommendation deleted.")


def submit_feedback_controller(
    db: Session,
    user_id: int,
    outfit_id: int,
    payload: RecommendationFeedbackRequest,
) -> OutfitFeedbackResponse:
    feedback, is_saved = submit_recommendation_feedback(db, user_id, outfit_id, payload)
    return _serialize_feedback(feedback, is_saved=is_saved)


def get_feedback_controller(
    db: Session,
    user_id: int,
    outfit_id: int,
) -> OutfitFeedbackResponse:
    feedback, is_saved = get_recommendation_feedback(db, user_id, outfit_id)
    return _serialize_feedback(feedback, is_saved=is_saved)
