from datetime import datetime

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.models import Booking, BookingStatus, Event
from app.validation import is_whole_number_at_least_one


class InvalidTicketCountError(Exception):
    pass


class NotEnoughSeatsError(Exception):
    pass


def book_tickets(
    session: Session, *, user_id: int, event_id: int, tickets: int, now: datetime
) -> Booking:
    if not is_whole_number_at_least_one(tickets):
        raise InvalidTicketCountError(
            f"Tickets must be a whole number of at least 1, got {tickets!r}."
        )
    event = session.get(Event, event_id)
    session.execute(
        update(Event)
        .where(Event.id == event_id)
        .values(seats_available=Event.seats_available - tickets)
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
