"""Repository operations for outfit calendar scheduling."""

from __future__ import annotations

import calendar
from datetime import date

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.db.exceptions import (
    InvalidDataError,
    OwnershipViolationError,
    RecordNotFoundError,
    normalize_pagination,
)
from app.modules.auth.repository import require_user_by_id
from app.modules.calendar.models import CalendarEvent
from app.modules.recommendations.models import Outfit
from app.services.database_service import translate_integrity_error


def _verify_outfit_ownership(db: Session, user_id: int, outfit_id: int) -> Outfit:
    outfit = db.scalars(
        select(Outfit).where(Outfit.id == outfit_id, Outfit.user_id == user_id)
    ).first()
    if outfit is None:
        raise OwnershipViolationError("Outfit does not exist or is not accessible.")
    return outfit


def create_calendar_event(
    db: Session,
    user_id: int,
    *,
    outfit_id: int,
    title: str,
    event_date: date,
    occasion: str | None = None,
    notes: str | None = None,
) -> CalendarEvent:
    """Schedule an owned outfit onto a user's calendar."""
    require_user_by_id(db, user_id)
    _verify_outfit_ownership(db, user_id, outfit_id)

    clean_title = title.strip()
    if not clean_title:
        raise InvalidDataError("Calendar event title cannot be empty.")

    event = CalendarEvent(
        user_id=user_id,
        outfit_id=outfit_id,
        title=clean_title,
        event_date=event_date,
        occasion=occasion.strip() if occasion and occasion.strip() else None,
        notes=notes,
    )
    db.add(event)
    try:
        db.flush()
    except IntegrityError as exc:
        raise translate_integrity_error(exc) from exc
    return event


def get_calendar_event(
    db: Session,
    user_id: int,
    event_id: int,
) -> CalendarEvent | None:
    """Retrieve a calendar event owned by ``user_id``."""
    stmt = (
        select(CalendarEvent)
        .options(selectinload(CalendarEvent.outfit))
        .where(CalendarEvent.id == event_id, CalendarEvent.user_id == user_id)
    )
    return db.scalars(stmt).first()


def require_calendar_event(
    db: Session,
    user_id: int,
    event_id: int,
) -> CalendarEvent:
    """Retrieve an owned calendar event or raise ``RecordNotFoundError``."""
    event = get_calendar_event(db, user_id, event_id)
    if event is None:
        raise RecordNotFoundError("Calendar event not found.")
    return event


def list_calendar_events(
    db: Session,
    user_id: int,
    *,
    limit: int = 20,
    offset: int = 0,
) -> list[CalendarEvent]:
    """List a user's calendar events in chronological order."""
    bounded_limit, bounded_offset = normalize_pagination(limit, offset)
    stmt = (
        select(CalendarEvent)
        .options(selectinload(CalendarEvent.outfit))
        .where(CalendarEvent.user_id == user_id)
        .order_by(CalendarEvent.event_date.asc(), CalendarEvent.id.asc())
        .limit(bounded_limit)
        .offset(bounded_offset)
    )
    return list(db.scalars(stmt).all())


def list_events_for_date(
    db: Session,
    user_id: int,
    event_date: date,
    *,
    limit: int = 20,
    offset: int = 0,
) -> list[CalendarEvent]:
    """List a user's calendar events scheduled for a specific date."""
    return list_events_in_range(
        db,
        user_id,
        event_date,
        event_date,
        limit=limit,
        offset=offset,
    )


def list_events_in_range(
    db: Session,
    user_id: int,
    start_date: date,
    end_date: date,
    *,
    limit: int = 20,
    offset: int = 0,
) -> list[CalendarEvent]:
    """List a user's calendar events within an inclusive date range."""
    if end_date < start_date:
        raise InvalidDataError("end_date must be on or after start_date.")
    bounded_limit, bounded_offset = normalize_pagination(limit, offset)
    stmt = (
        select(CalendarEvent)
        .options(selectinload(CalendarEvent.outfit))
        .where(
            CalendarEvent.user_id == user_id,
            CalendarEvent.event_date >= start_date,
            CalendarEvent.event_date <= end_date,
        )
        .order_by(CalendarEvent.event_date.asc(), CalendarEvent.id.asc())
        .limit(bounded_limit)
        .offset(bounded_offset)
    )
    return list(db.scalars(stmt).all())


def list_monthly_events(
    db: Session,
    user_id: int,
    year: int,
    month: int,
    *,
    limit: int = 100,
    offset: int = 0,
) -> list[CalendarEvent]:
    """List all calendar events for a given year and month."""
    if month < 1 or month > 12:
        raise InvalidDataError("Month must be between 1 and 12.")
    _, last_day = calendar.monthrange(year, month)
    start_date = date(year, month, 1)
    end_date = date(year, month, last_day)
    return list_events_in_range(db, user_id, start_date, end_date, limit=limit, offset=offset)


def update_calendar_event(
    db: Session,
    user_id: int,
    event_id: int,
    *,
    outfit_id: int | None = None,
    title: str | None = None,
    event_date: date | None = None,
    occasion: str | None = None,
    notes: str | None = None,
) -> CalendarEvent:
    """Update fields on an owned calendar event."""
    event = require_calendar_event(db, user_id, event_id)

    if outfit_id is not None:
        _verify_outfit_ownership(db, user_id, outfit_id)
        event.outfit_id = outfit_id
    if title is not None:
        clean_title = title.strip()
        if not clean_title:
            raise InvalidDataError("Calendar event title cannot be empty.")
        event.title = clean_title
    if event_date is not None:
        event.event_date = event_date
    if occasion is not None:
        event.occasion = occasion.strip() if occasion.strip() else None
    if notes is not None:
        event.notes = notes

    try:
        db.flush()
    except IntegrityError as exc:
        raise translate_integrity_error(exc) from exc
    return event


def delete_calendar_event(db: Session, user_id: int, event_id: int) -> bool:
    """Delete an owned calendar event."""
    event = require_calendar_event(db, user_id, event_id)
    db.delete(event)
    db.flush()
    return True
