from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Response, status

from app.api.deps import AdminUser, CurrentUser, DbSession, Now
from app.api.schemas import AddSeatsRequest, EventCreate, EventResponse, EventUpdate
from app.services.events import (
    add_seats,
    create_event,
    delete_event,
    get_event_or_raise,
    list_upcoming_events,
    search_events,
    update_event,
)

router = APIRouter(prefix="/api/events", tags=["events"])


@router.get("", response_model=list[EventResponse])
def list_events(_user: CurrentUser, session: DbSession, now: Now):
    return list_upcoming_events(session, now=now)


@router.get("/search", response_model=list[EventResponse])
def search(
    _user: CurrentUser,
    session: DbSession,
    now: Now,
    name: str | None = None,
    venue: str | None = None,
    category: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    min_price: Decimal | None = None,
    max_price: Decimal | None = None,
):
    return search_events(
        session,
        now=now,
        name=name,
        venue=venue,
        category=category,
        date_from=date_from,
        date_to=date_to,
        min_price=min_price,
        max_price=max_price,
    )


@router.get("/{event_id}", response_model=EventResponse)
def get_event(event_id: int, _user: CurrentUser, session: DbSession):
    return get_event_or_raise(session, event_id)


@router.post("", status_code=status.HTTP_201_CREATED, response_model=EventResponse)
def create(payload: EventCreate, _admin: AdminUser, session: DbSession):
    return create_event(session, **payload.model_dump())


@router.put("/{event_id}", response_model=EventResponse)
def update(event_id: int, payload: EventUpdate, _admin: AdminUser, session: DbSession):
    return update_event(session, event_id, **payload.model_dump())


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete(event_id: int, _admin: AdminUser, session: DbSession) -> Response:
    delete_event(session, event_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{event_id}/add-seats", response_model=EventResponse)
def add_seats_to_event(
    event_id: int, payload: AddSeatsRequest, _admin: AdminUser, session: DbSession
):
    return add_seats(session, event_id, payload.seats)
