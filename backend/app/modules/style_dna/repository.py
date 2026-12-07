"""Repository operations for Style DNA, aesthetics, and body analysis records."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.exceptions import (
    DuplicateRecordError,
    InvalidDataError,
    RecordNotFoundError,
    normalize_pagination,
)
from app.modules.auth.repository import require_user_by_id
from app.modules.style_dna.models import Aesthetic, BodyAnalysis, StyleDNA, UserAesthetic
from app.services.database_service import translate_integrity_error


def get_style_dna(db: Session, user_id: int) -> StyleDNA | None:
    """Retrieve a user's Style DNA profile, or ``None`` if not yet created."""
    stmt = select(StyleDNA).where(StyleDNA.user_id == user_id)
    return db.scalars(stmt).first()


def upsert_style_dna(
    db: Session,
    user_id: int,
    *,
    user_type: str | None = None,
    preferred_colors: list[str] | None = None,
    style_description: str | None = None,
) -> StyleDNA:
    """Create or update a user's Style DNA profile."""
    require_user_by_id(db, user_id)
    profile = get_style_dna(db, user_id)

    if profile is None:
        profile = StyleDNA(
            user_id=user_id,
            user_type=user_type.strip() if isinstance(user_type, str) else user_type,
            preferred_colors=list(preferred_colors) if preferred_colors is not None else [],
            style_description=style_description,
        )
        db.add(profile)
    else:
        if user_type is not None:
            profile.user_type = user_type.strip() if user_type.strip() else None
        if preferred_colors is not None:
            profile.preferred_colors = list(preferred_colors)
        if style_description is not None:
            profile.style_description = style_description

    try:
        db.flush()
    except IntegrityError as exc:
        raise translate_integrity_error(exc) from exc
    return profile


def update_preferred_colors(
    db: Session,
    user_id: int,
    preferred_colors: list[str],
) -> StyleDNA:
    """Update (or create and set) preferred colors in a user's Style DNA."""
    cleaned = [c.strip() for c in preferred_colors if c and c.strip()]
    return upsert_style_dna(db, user_id, preferred_colors=cleaned)


def update_user_type(
    db: Session,
    user_id: int,
    user_type: str | None,
) -> StyleDNA:
    """Update the ``user_type`` classification in a user's Style DNA."""
    require_user_by_id(db, user_id)
    profile = get_style_dna(db, user_id)
    cleaned = user_type.strip() if user_type and user_type.strip() else None
    if profile is None:
        profile = StyleDNA(user_id=user_id, user_type=cleaned, preferred_colors=[])
        db.add(profile)
    else:
        profile.user_type = cleaned
    db.flush()
    return profile


def update_style_description(
    db: Session,
    user_id: int,
    style_description: str | None,
) -> StyleDNA:
    """Update the free-text style description in a user's Style DNA."""
    require_user_by_id(db, user_id)
    profile = get_style_dna(db, user_id)
    if profile is None:
        profile = StyleDNA(
            user_id=user_id,
            style_description=style_description,
            preferred_colors=[],
        )
        db.add(profile)
    else:
        profile.style_description = style_description
    db.flush()
    return profile


def list_aesthetics(
    db: Session,
    *,
    limit: int = 20,
    offset: int = 0,
) -> list[Aesthetic]:
    """List available fashion aesthetics from the shared catalog."""
    bounded_limit, bounded_offset = normalize_pagination(limit, offset)
    stmt = (
        select(Aesthetic)
        .order_by(Aesthetic.name.asc(), Aesthetic.id.asc())
        .limit(bounded_limit)
        .offset(bounded_offset)
    )
    return list(db.scalars(stmt).all())


def list_user_aesthetics(db: Session, user_id: int) -> list[Aesthetic]:
    """Retrieve aesthetics selected by a user in deterministic name order."""
    stmt = (
        select(Aesthetic)
        .join(UserAesthetic, UserAesthetic.aesthetic_id == Aesthetic.id)
        .where(UserAesthetic.user_id == user_id)
        .order_by(Aesthetic.name.asc(), Aesthetic.id.asc())
    )
    return list(db.scalars(stmt).all())


def add_user_aesthetic(db: Session, user_id: int, aesthetic_id: int) -> UserAesthetic:
    """Associate a catalog aesthetic with a user, rejecting duplicates."""
    require_user_by_id(db, user_id)
    aesthetic = db.get(Aesthetic, aesthetic_id)
    if aesthetic is None:
        raise RecordNotFoundError("Aesthetic not found.")

    existing = db.scalars(
        select(UserAesthetic).where(
            UserAesthetic.user_id == user_id,
            UserAesthetic.aesthetic_id == aesthetic_id,
        )
    ).first()
    if existing is not None:
        raise DuplicateRecordError("Aesthetic is already linked to this user.")

    assoc = UserAesthetic(user_id=user_id, aesthetic_id=aesthetic_id)
    db.add(assoc)
    db.flush()
    return assoc


def remove_user_aesthetic(db: Session, user_id: int, aesthetic_id: int) -> bool:
    """Remove a user's aesthetic selection. Returns True if a link was deleted."""
    stmt = delete(UserAesthetic).where(
        UserAesthetic.user_id == user_id,
        UserAesthetic.aesthetic_id == aesthetic_id,
    )
    result = db.execute(stmt)
    db.flush()
    return bool(result.rowcount)


def replace_user_aesthetics(
    db: Session,
    user_id: int,
    aesthetic_ids: list[int],
) -> list[Aesthetic]:
    """Atomically replace a user's selected aesthetics with ``aesthetic_ids``."""
    require_user_by_id(db, user_id)
    unique_ids = list(dict.fromkeys(aesthetic_ids))

    if unique_ids:
        found_ids = set(
            db.scalars(select(Aesthetic.id).where(Aesthetic.id.in_(unique_ids))).all()
        )
        missing = set(unique_ids) - found_ids
        if missing:
            raise RecordNotFoundError("One or more selected aesthetics do not exist.")

    db.execute(delete(UserAesthetic).where(UserAesthetic.user_id == user_id))
    for aesthetic_id in unique_ids:
        db.add(UserAesthetic(user_id=user_id, aesthetic_id=aesthetic_id))
    db.flush()
    return list_user_aesthetics(db, user_id)


def create_body_analysis(
    db: Session,
    user_id: int,
    *,
    image_url: str | None = None,
    proportion_summary: dict[str, Any] | None = None,
    analysis_description: str | None = None,
    user_confirmed: bool = False,
    consent_at: datetime | None = None,
) -> BodyAnalysis:
    """Create an optional body proportion analysis record.

    Enforces explicit ``consent_at`` whenever a private ``image_url`` is supplied.
    """
    require_user_by_id(db, user_id)
    clean_image = image_url.strip() if image_url and image_url.strip() else None
    if clean_image is not None and consent_at is None:
        raise InvalidDataError("Explicit consent timestamp is required for photo-based analysis.")

    record = BodyAnalysis(
        user_id=user_id,
        image_url=clean_image,
        proportion_summary=dict(proportion_summary) if proportion_summary is not None else None,
        analysis_description=analysis_description,
        user_confirmed=bool(user_confirmed),
        consent_at=consent_at,
    )
    db.add(record)
    try:
        db.flush()
    except IntegrityError as exc:
        raise translate_integrity_error(exc) from exc
    return record


def get_body_analysis(
    db: Session,
    user_id: int,
    analysis_id: int,
) -> BodyAnalysis | None:
    """Retrieve a body analysis record owned by ``user_id``."""
    stmt = select(BodyAnalysis).where(
        BodyAnalysis.id == analysis_id,
        BodyAnalysis.user_id == user_id,
    )
    return db.scalars(stmt).first()


def list_body_analyses(
    db: Session,
    user_id: int,
    *,
    confirmed_only: bool = False,
    limit: int = 20,
    offset: int = 0,
) -> list[BodyAnalysis]:
    """List body analysis records owned by ``user_id``."""
    bounded_limit, bounded_offset = normalize_pagination(limit, offset)
    stmt = select(BodyAnalysis).where(BodyAnalysis.user_id == user_id)
    if confirmed_only:
        stmt = stmt.where(BodyAnalysis.user_confirmed.is_(True))
    stmt = (
        stmt.order_by(BodyAnalysis.created_at.desc(), BodyAnalysis.id.desc())
        .limit(bounded_limit)
        .offset(bounded_offset)
    )
    return list(db.scalars(stmt).all())


def update_body_analysis(
    db: Session,
    user_id: int,
    analysis_id: int,
    *,
    proportion_summary: dict[str, Any] | None = None,
    analysis_description: str | None = None,
    user_confirmed: bool | None = None,
) -> BodyAnalysis:
    """Update user-editable fields on an owned body analysis record."""
    record = get_body_analysis(db, user_id, analysis_id)
    if record is None:
        raise RecordNotFoundError("Body analysis record not found.")

    if proportion_summary is not None:
        record.proportion_summary = dict(proportion_summary)
    if analysis_description is not None:
        record.analysis_description = analysis_description
    if user_confirmed is not None:
        record.user_confirmed = bool(user_confirmed)

    db.flush()
    return record


def delete_body_analysis(db: Session, user_id: int, analysis_id: int) -> bool:
    """Delete an owned body analysis record from SQLite.

    Note:
        Deleting this database record does not delete any external Cloudinary
        photo reference; external asset cleanup must be coordinated separately.
    """
    record = get_body_analysis(db, user_id, analysis_id)
    if record is None:
        raise RecordNotFoundError("Body analysis record not found.")
    db.delete(record)
    db.flush()
    return True
