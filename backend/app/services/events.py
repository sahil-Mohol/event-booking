from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import EVENT_CODE_UNIQUE_CONSTRAINT, Event, EventCategory


class DuplicateEventCodeError(Exception):
    pass


class EventNotFoundError(Exception):
    pass


class InvalidCategoryError(Exception):
    pass


class InvalidSeatCountError(Exception):
    pass


class InvalidSearchRangeError(Exception):
    pass


def _violated_constraint(error: IntegrityError) -> str | None:
    """Name of the constraint Postgres reported, if the driver exposes it."""
    diag = getattr(error.orig, "diag", None)
    return getattr(diag, "constraint_name", None)


def _get_event_or_raise(session: Session, event_id: int) -> Event:
    event = session.get(Event, event_id)
    if event is None:
        raise EventNotFoundError(f"Event {event_id} does not exist.")
    return event


def _ensure_valid_category(category: str) -> None:
    if category not in set(EventCategory):
        allowed = ", ".join(EventCategory)
        raise InvalidCategoryError(f"Category {category!r} is not one of: {allowed}.")


def _commit_rejecting_duplicate_code(session: Session, code: str) -> None:
    """Commit; on failure roll back, turning a duplicate code into DuplicateEventCodeError."""
    try:
        session.commit()
    except IntegrityError as error:
        session.rollback()
        if _violated_constraint(error) == EVENT_CODE_UNIQUE_CONSTRAINT:
            raise DuplicateEventCodeError(f"Event code {code!r} already exists.") from error
        raise


def create_event(
    session: Session,
    *,
    code: str,
    name: str,
    venue: str,
    category: str,
    starts_at: datetime,
    ticket_price: Decimal,
    seats_available: int,
) -> Event:
    _ensure_valid_category(category)
    event = Event(
        code=code,
        name=name,
        venue=venue,
        category=category,
        starts_at=starts_at,
        ticket_price=ticket_price,
        seats_available=seats_available,
    )
    session.add(event)
    _commit_rejecting_duplicate_code(session, code)
    return event


def update_event(
    session: Session,
    event_id: int,
    *,
    code: str,
    name: str,
    venue: str,
    category: str,
    starts_at: datetime,
    ticket_price: Decimal,
) -> Event:
    event = _get_event_or_raise(session, event_id)
    _ensure_valid_category(category)
    event.code = code
    event.name = name
    event.venue = venue
    event.category = category
    event.starts_at = starts_at
    event.ticket_price = ticket_price
    _commit_rejecting_duplicate_code(session, code)
    return event


def list_upcoming_events(session: Session, *, now: datetime) -> list[Event]:
    query = select(Event).where(Event.starts_at > now).order_by(Event.starts_at)
    return list(session.scalars(query))


def delete_event(session: Session, event_id: int) -> None:
    event = _get_event_or_raise(session, event_id)
    session.delete(event)
    session.commit()


def add_seats(session: Session, event_id: int, seats: int) -> Event:
    if not isinstance(seats, int) or seats < 1:
        raise InvalidSeatCountError(
            f"Seats to add must be a whole number of at least 1, got {seats!r}."
        )
    event = _get_event_or_raise(session, event_id)
    # Increment in SQL, not Python, so concurrent changes to the count aren't lost.
    event.seats_available = Event.seats_available + seats
    session.commit()
    return event


def search_events(
    session: Session,
    *,
    now: datetime,
    name: str | None = None,
    venue: str | None = None,
    category: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    min_price: Decimal | None = None,
    max_price: Decimal | None = None,
) -> list[Event]:
    if min_price is not None and max_price is not None and min_price > max_price:
        raise InvalidSearchRangeError(
            f"min_price {min_price} is greater than max_price {max_price}."
        )
    if date_from is not None and date_to is not None and date_from > date_to:
        raise InvalidSearchRangeError(f"date_from {date_from} is after date_to {date_to}.")

    query = select(Event).where(Event.starts_at > now)
    if name is not None:
        query = query.where(Event.name.icontains(name, autoescape=True))
    if venue is not None:
        query = query.where(Event.venue.icontains(venue, autoescape=True))
    if category is not None:
        _ensure_valid_category(category)
        query = query.where(Event.category == category)
    if date_from is not None:
        query = query.where(Event.starts_at >= datetime.combine(date_from, time.min, UTC))
    if date_to is not None:
        next_day = datetime.combine(date_to + timedelta(days=1), time.min, UTC)
        query = query.where(Event.starts_at < next_day)
    if min_price is not None:
        query = query.where(Event.ticket_price >= min_price)
    if max_price is not None:
        query = query.where(Event.ticket_price <= max_price)
    return list(session.scalars(query.order_by(Event.starts_at)))
