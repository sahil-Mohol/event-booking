from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession, Now
from app.api.schemas import EventResponse
from app.services.events import list_upcoming_events

router = APIRouter(prefix="/api/events", tags=["events"])


@router.get("", response_model=list[EventResponse])
def list_events(_user: CurrentUser, session: DbSession, now: Now):
    return list_upcoming_events(session, now=now)
