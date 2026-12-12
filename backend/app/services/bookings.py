from datetime import datetime

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.models import Booking, BookingStatus, Event


class InvalidTicketCountError(Exception):
    pass


def book_tickets(
    session: Session, *, user_id: int, event_id: int, tickets: int, now: datetime
) -> Booking:
    # bool is a subclass of int in Python, so True would otherwise pass as 1.
    if isinstance(tickets, bool) or not isinstance(tickets, int) or tickets < 1:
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
