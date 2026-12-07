"""Business logic for outfit calendar planning."""

from __future__ import annotations

from datetime import date

from sqlalchemy.orm import Session

from app.db.exceptions import InvalidDataError
from app.modules.calendar.calendar_validation import (
    CalendarEventCreateRequest,
    CalendarEventUpdateRequest,
)
from app.modules.calendar.models import CalendarEvent
from app.modules.calendar.repository import (
    create_calendar_event,
    delete_calendar_event,
    list_calendar_events,
    list_events_for_date,
    list_events_in_range,
    list_monthly_events,
    require_calendar_event,
    update_calendar_event,
)
from app.modules.recommendations.repository import create_outfit
from app.services.database_service import transaction_scope


def _normalize_optional_text(value: str | None) -> str | None:
    if value is None:
        return None
    clean = value.strip()
    return clean or None


def create_user_calendar_event(
    db: Session,
    user_id: int,
    payload: CalendarEventCreateRequest,
) -> CalendarEvent:
    """Create a calendar entry linked to an existing outfit or wardrobe items."""
    clean_occasion = _normalize_optional_text(payload.occasion)
    clean_notes = _normalize_optional_text(payload.notes)

    with transaction_scope(db):
        if payload.outfit_id is not None:
            target_outfit_id = payload.outfit_id
        else:
            outfit = create_outfit(
                db,
                user_id,
                name=payload.title,
                occasion=clean_occasion,
                is_saved=True,
                clothing_item_ids=payload.clothing_item_ids,
            )
            target_outfit_id = outfit.id

        event = create_calendar_event(
            db,
            user_id,
            outfit_id=target_outfit_id,
            title=payload.title,
            event_date=payload.event_date,
            occasion=clean_occasion,
            notes=clean_notes,
        )

    return require_calendar_event(db, user_id, event.id)


def list_user_calendar_events(
    db: Session,
    user_id: int,
    *,
    event_date: date | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    year: int | None = None,
    month: int | None = None,
    limit: int = 20,
    offset: int = 0,
) -> list[CalendarEvent]:
    """List a user's calendar entries with optional single-date, range, or monthly filtering."""
    has_date = event_date is not None
    has_range = start_date is not None or end_date is not None
    has_month = year is not None or month is not None

    if sum((has_date, has_range, has_month)) > 1:
        raise InvalidDataError(
            "Specify only one filter mode: event_date, start_date/end_date, or year/month."
        )

    if has_date:
        assert event_date is not None
        return list_events_for_date(db, user_id, event_date, limit=limit, offset=offset)

    if has_range:
        if start_date is None or end_date is None:
            raise InvalidDataError("Both start_date and end_date are required for range filtering.")
        return list_events_in_range(db, user_id, start_date, end_date, limit=limit, offset=offset)

    if has_month:
        if year is None or month is None:
            raise InvalidDataError("Both year and month are required for monthly filtering.")
        return list_monthly_events(db, user_id, year, month, limit=limit, offset=offset)

    return list_calendar_events(db, user_id, limit=limit, offset=offset)


def get_user_calendar_event(db: Session, user_id: int, event_id: int) -> CalendarEvent:
    """Retrieve a single calendar entry owned by ``user_id``."""
    return require_calendar_event(db, user_id, event_id)


def update_user_calendar_event(
    db: Session,
    user_id: int,
    event_id: int,
    payload: CalendarEventUpdateRequest,
) -> CalendarEvent:
    """Update allowed fields on a calendar entry owned by ``user_id``."""
    updates = payload.model_dump(exclude_unset=True)

    with transaction_scope(db):
        existing = require_calendar_event(db, user_id, event_id)

        target_outfit_id: int | None = updates.get("outfit_id")
        if "clothing_item_ids" in updates:
            outfit_name = updates.get("title") or existing.title
            outfit_occasion = (
                _normalize_optional_text(updates["occasion"])
                if "occasion" in updates
                else existing.occasion
            )
            outfit = create_outfit(
                db,
                user_id,
                name=outfit_name,
                occasion=outfit_occasion,
                is_saved=True,
                clothing_item_ids=updates["clothing_item_ids"],
            )
            target_outfit_id = outfit.id

        event = update_calendar_event(
            db,
            user_id,
            event_id,
            outfit_id=target_outfit_id,
            title=updates.get("title"),
            event_date=updates.get("event_date"),
            occasion=updates.get("occasion"),
            notes=updates.get("notes"),
        )
        if "occasion" in updates and updates["occasion"] is None:
            event.occasion = None
        if "notes" in updates:
            event.notes = _normalize_optional_text(updates["notes"])
        db.flush()

    return require_calendar_event(db, user_id, event_id)


def delete_user_calendar_event(db: Session, user_id: int, event_id: int) -> None:
    """Delete a calendar entry owned by ``user_id``."""
    with transaction_scope(db):
        delete_calendar_event(db, user_id, event_id)
