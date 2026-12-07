"""Business logic for Style DNA, aesthetic preferences, and body profile records."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.db.exceptions import DuplicateRecordError, RecordNotFoundError
from app.modules.style_dna.models import Aesthetic, BodyAnalysis, StyleDNA
from app.modules.style_dna.repository import (
    add_user_aesthetic,
    create_body_analysis,
    delete_body_analysis,
    get_body_analysis,
    get_style_dna,
    list_body_analyses,
    list_user_aesthetics,
    remove_user_aesthetic,
    replace_user_aesthetics,
    update_body_analysis,
    update_style_description,
    update_user_type,
    upsert_style_dna,
)
from app.modules.style_dna.style_dna_validation import (
    BodyAnalysisCreateRequest,
    BodyAnalysisUpdateRequest,
    StyleDNACreateOrReplaceRequest,
    StyleDNAPatchRequest,
)
from app.services.database_service import transaction_scope


def create_user_style_dna(
    db: Session,
    user_id: int,
    payload: StyleDNACreateOrReplaceRequest,
) -> StyleDNA:
    """Create a user's Style DNA profile, rejecting duplicate creation."""
    if get_style_dna(db, user_id) is not None:
        raise DuplicateRecordError("Style DNA profile already exists.")

    with transaction_scope(db):
        profile = upsert_style_dna(
            db,
            user_id,
            user_type=payload.user_type,
            preferred_colors=payload.preferred_colors,
            style_description=payload.style_description,
        )
    db.refresh(profile)
    return profile


def upsert_user_style_dna(
    db: Session,
    user_id: int,
    payload: StyleDNACreateOrReplaceRequest,
) -> StyleDNA:
    """Create or replace a user's Style DNA profile."""
    with transaction_scope(db):
        profile = upsert_style_dna(
            db,
            user_id,
            user_type=payload.user_type,
            preferred_colors=payload.preferred_colors,
            style_description=payload.style_description,
        )
        if payload.user_type is None:
            profile = update_user_type(db, user_id, None)
        if payload.style_description is None:
            profile = update_style_description(db, user_id, None)
    db.refresh(profile)
    return profile


def patch_user_style_dna(
    db: Session,
    user_id: int,
    payload: StyleDNAPatchRequest,
) -> StyleDNA:
    """Partially update (or initialize) a user's Style DNA profile."""
    fields = payload.model_fields_set
    with transaction_scope(db):
        profile = upsert_style_dna(
            db,
            user_id,
            user_type=payload.user_type if "user_type" in fields else None,
            preferred_colors=payload.preferred_colors if "preferred_colors" in fields else None,
            style_description=payload.style_description if "style_description" in fields else None,
        )
        if "user_type" in fields and payload.user_type is None:
            profile = update_user_type(db, user_id, None)
        if "style_description" in fields and payload.style_description is None:
            profile = update_style_description(db, user_id, None)
    db.refresh(profile)
    return profile


def get_user_selected_aesthetics(db: Session, user_id: int) -> list[Aesthetic]:
    """Retrieve all aesthetics currently selected by the authenticated user."""
    return list_user_aesthetics(db, user_id)


def replace_selected_aesthetics(
    db: Session,
    user_id: int,
    aesthetic_ids: list[int],
) -> list[Aesthetic]:
    """Atomically replace the authenticated user's selected aesthetics."""
    with transaction_scope(db):
        aesthetics = replace_user_aesthetics(db, user_id, aesthetic_ids)
    return aesthetics


def add_selected_aesthetic(db: Session, user_id: int, aesthetic_id: int) -> None:
    """Link a single catalog aesthetic to the authenticated user."""
    with transaction_scope(db):
        add_user_aesthetic(db, user_id, aesthetic_id)


def remove_selected_aesthetic(db: Session, user_id: int, aesthetic_id: int) -> None:
    """Unlink a catalog aesthetic from the authenticated user."""
    with transaction_scope(db):
        removed = remove_user_aesthetic(db, user_id, aesthetic_id)
    if not removed:
        raise RecordNotFoundError("Aesthetic selection not found.")


def list_user_body_analyses(
    db: Session,
    user_id: int,
    *,
    confirmed_only: bool = False,
    limit: int = 20,
    offset: int = 0,
) -> list[BodyAnalysis]:
    """List body-profile analysis records owned by the authenticated user."""
    return list_body_analyses(
        db,
        user_id,
        confirmed_only=confirmed_only,
        limit=limit,
        offset=offset,
    )


def create_user_body_analysis(
    db: Session,
    user_id: int,
    payload: BodyAnalysisCreateRequest,
) -> BodyAnalysis:
    """Create a body-profile analysis record owned by the authenticated user."""
    with transaction_scope(db):
        record = create_body_analysis(
            db,
            user_id,
            image_url=payload.image_url,
            proportion_summary=payload.proportion_summary,
            analysis_description=payload.analysis_description,
            user_confirmed=payload.user_confirmed,
            consent_at=payload.consent_at,
        )
    db.refresh(record)
    return record


def get_user_body_analysis(db: Session, user_id: int, analysis_id: int) -> BodyAnalysis:
    """Retrieve a single body-profile analysis record owned by the authenticated user."""
    record = get_body_analysis(db, user_id, analysis_id)
    if record is None:
        raise RecordNotFoundError("Body analysis record not found.")
    return record


def update_user_body_analysis(
    db: Session,
    user_id: int,
    analysis_id: int,
    payload: BodyAnalysisUpdateRequest,
) -> BodyAnalysis:
    """Update an owned body-profile analysis record."""
    with transaction_scope(db):
        record = update_body_analysis(
            db,
            user_id,
            analysis_id,
            proportion_summary=payload.proportion_summary,
            analysis_description=payload.analysis_description,
            user_confirmed=payload.user_confirmed,
        )
    db.refresh(record)
    return record


def delete_user_body_analysis(db: Session, user_id: int, analysis_id: int) -> None:
    """Delete an owned body-profile analysis record."""
    with transaction_scope(db):
        delete_body_analysis(db, user_id, analysis_id)
