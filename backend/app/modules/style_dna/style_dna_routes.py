"""FastAPI routes for Style DNA, user aesthetics, and body profile management."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Path, Query, status
from sqlalchemy.orm import Session

from app.dependencies import get_current_active_user, get_db
from app.modules.auth.models import User
from app.modules.style_dna.style_dna_controller import (
    add_user_aesthetic_controller,
    create_body_analysis_controller,
    create_style_dna_controller,
    delete_body_analysis_controller,
    get_body_analysis_controller,
    list_body_analyses_controller,
    list_user_aesthetics_controller,
    patch_style_dna_controller,
    remove_user_aesthetic_controller,
    replace_user_aesthetics_controller,
    update_body_analysis_controller,
    upsert_style_dna_controller,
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

style_dna_router = APIRouter(prefix="/style-dna", tags=["Style DNA"])
body_analysis_router = APIRouter(prefix="/body-analyses", tags=["Body Profile"])


@style_dna_router.post(
    "",
    response_model=StyleDNAResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_my_style_dna(
    payload: StyleDNACreateOrReplaceRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> StyleDNAResponse:
    """Create the authenticated user's Style DNA profile."""
    return create_style_dna_controller(db, current_user.id, payload)


@style_dna_router.put(
    "",
    response_model=StyleDNAResponse,
    status_code=status.HTTP_200_OK,
)
def upsert_my_style_dna(
    payload: StyleDNACreateOrReplaceRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> StyleDNAResponse:
    """Create or replace the authenticated user's Style DNA profile."""
    return upsert_style_dna_controller(db, current_user.id, payload)


@style_dna_router.patch(
    "",
    response_model=StyleDNAResponse,
    status_code=status.HTTP_200_OK,
)
def patch_my_style_dna(
    payload: StyleDNAPatchRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> StyleDNAResponse:
    """Partially update the authenticated user's Style DNA profile."""
    return patch_style_dna_controller(db, current_user.id, payload)


@style_dna_router.get(
    "/aesthetics",
    response_model=list[AestheticResponse],
    status_code=status.HTTP_200_OK,
)
def get_my_aesthetics(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> list[AestheticResponse]:
    """Retrieve fashion aesthetics selected by the authenticated user."""
    return list_user_aesthetics_controller(db, current_user.id)


@style_dna_router.put(
    "/aesthetics",
    response_model=list[AestheticResponse],
    status_code=status.HTTP_200_OK,
)
def replace_my_aesthetics(
    payload: UserAestheticsUpdateRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> list[AestheticResponse]:
    """Atomically replace the authenticated user's selected fashion aesthetics."""
    return replace_user_aesthetics_controller(db, current_user.id, payload)


@style_dna_router.post(
    "/aesthetics/{aesthetic_id}",
    response_model=MessageResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_my_aesthetic(
    aesthetic_id: int = Path(..., ge=1),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Add a single fashion aesthetic to the authenticated user's preferences."""
    return add_user_aesthetic_controller(db, current_user.id, aesthetic_id)


@style_dna_router.delete(
    "/aesthetics/{aesthetic_id}",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
)
def remove_my_aesthetic(
    aesthetic_id: int = Path(..., ge=1),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Remove a fashion aesthetic from the authenticated user's preferences."""
    return remove_user_aesthetic_controller(db, current_user.id, aesthetic_id)


@body_analysis_router.get(
    "",
    response_model=PaginatedResponse[BodyAnalysisResponse],
    status_code=status.HTTP_200_OK,
)
def list_my_body_analyses(
    confirmed_only: bool = Query(default=False),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[BodyAnalysisResponse]:
    """List body-profile analyses owned by the authenticated user."""
    return list_body_analyses_controller(
        db,
        current_user.id,
        confirmed_only=confirmed_only,
        limit=limit,
        offset=offset,
    )


@body_analysis_router.post(
    "",
    response_model=BodyAnalysisResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_my_body_analysis(
    payload: BodyAnalysisCreateRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> BodyAnalysisResponse:
    """Create a body-profile analysis record owned by the authenticated user."""
    return create_body_analysis_controller(db, current_user.id, payload)


@body_analysis_router.get(
    "/{analysis_id}",
    response_model=BodyAnalysisResponse,
    status_code=status.HTTP_200_OK,
)
def get_my_body_analysis(
    analysis_id: int = Path(..., ge=1),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> BodyAnalysisResponse:
    """Retrieve a single body-profile analysis record owned by the authenticated user."""
    return get_body_analysis_controller(db, current_user.id, analysis_id)


@body_analysis_router.patch(
    "/{analysis_id}",
    response_model=BodyAnalysisResponse,
    status_code=status.HTTP_200_OK,
)
def update_my_body_analysis(
    payload: BodyAnalysisUpdateRequest,
    analysis_id: int = Path(..., ge=1),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> BodyAnalysisResponse:
    """Update an owned body-profile analysis record."""
    return update_body_analysis_controller(db, current_user.id, analysis_id, payload)


@body_analysis_router.delete(
    "/{analysis_id}",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
)
def delete_my_body_analysis(
    analysis_id: int = Path(..., ge=1),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Delete an owned body-profile analysis record."""
    return delete_body_analysis_controller(db, current_user.id, analysis_id)
