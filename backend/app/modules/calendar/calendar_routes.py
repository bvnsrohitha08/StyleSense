"""FastAPI routes for the authenticated user's outfit calendar."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Path, Query, status
from sqlalchemy.orm import Session

from app.dependencies import get_current_active_user, get_db
from app.modules.auth.models import User
from app.modules.calendar.calendar_controller import (
    create_calendar_event_controller,
    delete_calendar_event_controller,
    get_calendar_event_controller,
    list_calendar_events_controller,
    update_calendar_event_controller,
)
from app.modules.calendar.calendar_validation import (
    CalendarEventCreateRequest,
    CalendarEventResponse,
    CalendarEventUpdateRequest,
)
from app.schemas.common import MessageResponse, PaginatedResponse

router = APIRouter(prefix="/calendar", tags=["Calendar"])


@router.post(
    "",
    response_model=CalendarEventResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_my_calendar_event(
    payload: CalendarEventCreateRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> CalendarEventResponse:
    """Schedule a planned outfit onto the authenticated user's calendar."""
    return create_calendar_event_controller(db, current_user.id, payload)


@router.get(
    "",
    response_model=PaginatedResponse[CalendarEventResponse],
    status_code=status.HTTP_200_OK,
)
def list_my_calendar_events(
    event_date: date | None = Query(default=None),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    year: int | None = Query(default=None, ge=1900, le=2100),
    month: int | None = Query(default=None, ge=1, le=12),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[CalendarEventResponse]:
    """List calendar entries owned by the authenticated user with optional date filtering."""
    return list_calendar_events_controller(
        db,
        current_user.id,
        event_date=event_date,
        start_date=start_date,
        end_date=end_date,
        year=year,
        month=month,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/{event_id}",
    response_model=CalendarEventResponse,
    status_code=status.HTTP_200_OK,
)
def get_my_calendar_event(
    event_id: int = Path(..., ge=1),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> CalendarEventResponse:
    """Retrieve a single planned calendar entry owned by the authenticated user."""
    return get_calendar_event_controller(db, current_user.id, event_id)


@router.patch(
    "/{event_id}",
    response_model=CalendarEventResponse,
    status_code=status.HTTP_200_OK,
)
def update_my_calendar_event(
    payload: CalendarEventUpdateRequest,
    event_id: int = Path(..., ge=1),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> CalendarEventResponse:
    """Update a planned calendar entry owned by the authenticated user."""
    return update_calendar_event_controller(db, current_user.id, event_id, payload)


@router.delete(
    "/{event_id}",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
)
def delete_my_calendar_event(
    event_id: int = Path(..., ge=1),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Delete a planned calendar entry owned by the authenticated user."""
    return delete_calendar_event_controller(db, current_user.id, event_id)
