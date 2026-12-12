from datetime import datetime
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models import Event


class DuplicateEventCodeError(Exception):
    pass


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
    session.commit()
    return event
