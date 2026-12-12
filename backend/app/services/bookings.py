from datetime import datetime

from sqlalchemy.orm import Session

from app.models import Booking


def book_tickets(
    session: Session, *, user_id: int, event_id: int, tickets: int, now: datetime
) -> Booking:
    raise NotImplementedError
