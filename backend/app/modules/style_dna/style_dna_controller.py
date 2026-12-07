"""Controller handlers for Style DNA, aesthetic preferences, and body profile endpoints."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.modules.style_dna.style_dna_service import (
    add_selected_aesthetic,
    create_user_body_analysis,
    create_user_style_dna,
    delete_user_body_analysis,
    get_user_body_analysis,
    get_user_selected_aesthetics,
    list_user_body_analyses,
    patch_user_style_dna,
    remove_selected_aesthetic,
    replace_selected_aesthetics,
    update_user_body_analysis,
    upsert_user_style_dna,
)
from app.modules.style_dna.style_dna_validation import (
    BodyAnalysisCreateRequest,
    BodyAnalysisResponse,
    BodyAnalysisUpdateRequest,
    StyleDNACreateOrReplaceRequest,
    StyleDNAPatchRequest,
    UserAestheticsUpdateRequest,
)
from app.schemas.common import (
    AestheticResponse,
    MessageResponse,
    PaginatedResponse,
    StyleDNAResponse,
)


def create_style_dna_controller(
    db: Session,
    user_id: int,
    payload: StyleDNACreateOrReplaceRequest,
) -> StyleDNAResponse:
    profile = create_user_style_dna(db, user_id, payload)
    return StyleDNAResponse.model_validate(profile)


def upsert_style_dna_controller(
    db: Session,
    user_id: int,
    payload: StyleDNACreateOrReplaceRequest,
) -> StyleDNAResponse:
    profile = upsert_user_style_dna(db, user_id, payload)
    return StyleDNAResponse.model_validate(profile)


def patch_style_dna_controller(
    db: Session,
    user_id: int,
    payload: StyleDNAPatchRequest,
) -> StyleDNAResponse:
    profile = patch_user_style_dna(db, user_id, payload)
    return StyleDNAResponse.model_validate(profile)


def list_user_aesthetics_controller(db: Session, user_id: int) -> list[AestheticResponse]:
    aesthetics = get_user_selected_aesthetics(db, user_id)
    return [AestheticResponse.model_validate(item) for item in aesthetics]


def replace_user_aesthetics_controller(
    db: Session,
    user_id: int,
    payload: UserAestheticsUpdateRequest,
) -> list[AestheticResponse]:
    aesthetics = replace_selected_aesthetics(db, user_id, payload.aesthetic_ids)
    return [AestheticResponse.model_validate(item) for item in aesthetics]


def add_user_aesthetic_controller(
    db: Session,
    user_id: int,
    aesthetic_id: int,
) -> MessageResponse:
    add_selected_aesthetic(db, user_id, aesthetic_id)
    return MessageResponse(message="Aesthetic added to preferences.")


def remove_user_aesthetic_controller(
    db: Session,
    user_id: int,
    aesthetic_id: int,
) -> MessageResponse:
    remove_selected_aesthetic(db, user_id, aesthetic_id)
    return MessageResponse(message="Aesthetic removed from preferences.")


def list_body_analyses_controller(
    db: Session,
    user_id: int,
    *,
    confirmed_only: bool,
    limit: int,
    offset: int,
) -> PaginatedResponse[BodyAnalysisResponse]:
    records = list_user_body_analyses(
        db,
        user_id,
        confirmed_only=confirmed_only,
        limit=limit,
        offset=offset,
    )
    items = [BodyAnalysisResponse.model_validate(record) for record in records]
    return PaginatedResponse(items=items, limit=limit, offset=offset, count=len(items))


def create_body_analysis_controller(
    db: Session,
    user_id: int,
    payload: BodyAnalysisCreateRequest,
) -> BodyAnalysisResponse:
    record = create_user_body_analysis(db, user_id, payload)
    return BodyAnalysisResponse.model_validate(record)


def get_body_analysis_controller(
    db: Session,
    user_id: int,
    analysis_id: int,
) -> BodyAnalysisResponse:
    record = get_user_body_analysis(db, user_id, analysis_id)
    return BodyAnalysisResponse.model_validate(record)


def update_body_analysis_controller(
    db: Session,
    user_id: int,
    analysis_id: int,
    payload: BodyAnalysisUpdateRequest,
) -> BodyAnalysisResponse:
    record = update_user_body_analysis(db, user_id, analysis_id, payload)
    return BodyAnalysisResponse.model_validate(record)


def delete_body_analysis_controller(
    db: Session,
    user_id: int,
    analysis_id: int,
) -> MessageResponse:
    delete_user_body_analysis(db, user_id, analysis_id)
    return MessageResponse(message="Body analysis deleted.")
