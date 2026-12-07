"""Controller handlers for outfit calendar endpoints."""

from __future__ import annotations

from datetime import date

from sqlalchemy.orm import Session

from app.modules.calendar.calendar_service import (
    create_user_calendar_event,
    delete_user_calendar_event,
    get_user_calendar_event,
    list_user_calendar_events,
    update_user_calendar_event,
)
from app.modules.calendar.calendar_validation import (
    CalendarEventCreateRequest,
    CalendarEventResponse,
    CalendarEventUpdateRequest,
)
from app.schemas.common import MessageResponse, PaginatedResponse


def create_calendar_event_controller(
    db: Session,
    user_id: int,
    payload: CalendarEventCreateRequest,
) -> CalendarEventResponse:
    event = create_user_calendar_event(db, user_id, payload)
    return CalendarEventResponse.model_validate(event)


def list_calendar_events_controller(
    db: Session,
    user_id: int,
    *,
    event_date: date | None,
    start_date: date | None,
    end_date: date | None,
    year: int | None,
    month: int | None,
    limit: int,
    offset: int,
) -> PaginatedResponse[CalendarEventResponse]:
    records = list_user_calendar_events(
        db,
        user_id,
        event_date=event_date,
        start_date=start_date,
        end_date=end_date,
        year=year,
        month=month,
        limit=limit,
        offset=offset,
    )
    items = [CalendarEventResponse.model_validate(record) for record in records]
    return PaginatedResponse(items=items, limit=limit, offset=offset, count=len(items))


def get_calendar_event_controller(
    db: Session,
    user_id: int,
    event_id: int,
) -> CalendarEventResponse:
    event = get_user_calendar_event(db, user_id, event_id)
    return CalendarEventResponse.model_validate(event)


def update_calendar_event_controller(
    db: Session,
    user_id: int,
    event_id: int,
    payload: CalendarEventUpdateRequest,
) -> CalendarEventResponse:
    event = update_user_calendar_event(db, user_id, event_id, payload)
    return CalendarEventResponse.model_validate(event)


def delete_calendar_event_controller(
    db: Session,
    user_id: int,
    event_id: int,
) -> MessageResponse:
    delete_user_calendar_event(db, user_id, event_id)
    return MessageResponse(message="Calendar event deleted.")
