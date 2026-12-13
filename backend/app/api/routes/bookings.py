from fastapi import APIRouter, status

from app.api.deps import CurrentUser, DbSession, Now
from app.api.schemas import BookingResponse, BookRequest
from app.services.bookings import book_tickets

router = APIRouter(tags=["bookings"])


@router.post(
    "/api/events/{event_id}/book",
    status_code=status.HTTP_201_CREATED,
    response_model=BookingResponse,
)
def book(event_id: int, payload: BookRequest, user: CurrentUser, session: DbSession, now: Now):
    return book_tickets(
        session, user_id=user.id, event_id=event_id, tickets=payload.tickets, now=now
    )
