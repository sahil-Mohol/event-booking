from datetime import date
from decimal import Decimal

from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession, Now
from app.api.schemas import EventResponse
from app.services.events import get_event_or_raise, list_upcoming_events, search_events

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
