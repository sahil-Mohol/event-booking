from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models import Booking, BookingStatus, Event
from app.services.events import get_event_or_raise
from app.validation import is_whole_number_at_least_one


class InvalidTicketCountError(Exception):
    pass


class NotEnoughSeatsError(Exception):
    pass


class EventAlreadyStartedError(Exception):
    pass


class BookingNotOwnedError(Exception):
    pass


class BookingAlreadyCancelledError(Exception):
    pass


class BookingNotFoundError(Exception):
    pass


def _ensure_not_started(event: Event, now: datetime) -> None:
    if event.starts_at <= now:
        raise EventAlreadyStartedError(f"Event {event.id} has already started.")


def book_tickets(
    session: Session, *, user_id: int, event_id: int, tickets: int, now: datetime
) -> Booking:
    if not is_whole_number_at_least_one(tickets):
        raise InvalidTicketCountError(
            f"Tickets must be a whole number of at least 1, got {tickets!r}."
        )
    event = get_event_or_raise(session, event_id)
    _ensure_not_started(event, now)
    # One conditional UPDATE: the check and the decrement happen atomically in the
    # database, so two concurrent bookings can never take the same seats.
    result = session.execute(
        update(Event)
        .where(Event.id == event_id, Event.seats_available >= tickets)
        .values(seats_available=Event.seats_available - tickets)
    )
    if result.rowcount == 0:
        session.rollback()
        raise NotEnoughSeatsError(
            f"Cannot book {tickets} tickets: only {event.seats_available} seats available."
        )
    booking = Booking(
        user_id=user_id,
        event_id=event_id,
        tickets=tickets,
        total_price=event.ticket_price * tickets,
        booked_at=now,
        status=BookingStatus.CONFIRMED,
    )
    session.add(booking)
    session.commit()
    return booking


def cancel_booking(session: Session, *, booking_id: int, user_id: int, now: datetime) -> Booking:
    booking = session.get(Booking, booking_id)
    if booking is None:
        raise BookingNotFoundError(f"Booking {booking_id} does not exist.")
    if booking.user_id != user_id:
        raise BookingNotOwnedError(f"Booking {booking_id} belongs to another user.")
    event = session.get(Event, booking.event_id)
    _ensure_not_started(event, now)
    # Conditional UPDATE: only a still-confirmed booking flips, so two concurrent
    # cancels can't both return the seats.
    result = session.execute(
        update(Booking)
        .where(Booking.id == booking_id, Booking.status == BookingStatus.CONFIRMED)
        .values(status=BookingStatus.CANCELLED)
    )
    if result.rowcount == 0:
        session.rollback()
        raise BookingAlreadyCancelledError(f"Booking {booking_id} is already cancelled.")
    session.execute(
        update(Event)
        .where(Event.id == booking.event_id)
        .values(seats_available=Event.seats_available + booking.tickets)
    )
    session.commit()
    return booking


def list_user_bookings(session: Session, user_id: int) -> list[Booking]:
    """All of the user's bookings, cancelled ones included, newest first."""
    query = (
        select(Booking)
        .where(Booking.user_id == user_id)
        .order_by(Booking.booked_at.desc(), Booking.id.desc())
    )
    return list(session.scalars(query))
