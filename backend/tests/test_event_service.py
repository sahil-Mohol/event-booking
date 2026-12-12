from datetime import UTC, datetime
from decimal import Decimal

from app.models import Event
from app.services.events import create_event


def test_create_event_stores_all_fields_and_returns_it_with_an_id(db_session):
    event = create_event(
        db_session,
        code="EVT-001",
        name="Rock Night",
        venue="Town Hall",
        category="concert",
        starts_at=datetime(2027, 3, 14, 19, 30, tzinfo=UTC),
        ticket_price=Decimal("499.00"),
        seats_available=100,
    )

    assert event.id is not None

    db_session.expire_all()  # force the next read to come from the database
    stored = db_session.get(Event, event.id)

    assert stored is not None
    assert stored.code == "EVT-001"
    assert stored.name == "Rock Night"
    assert stored.venue == "Town Hall"
    assert stored.category == "concert"
    assert stored.starts_at == datetime(2027, 3, 14, 19, 30, tzinfo=UTC)
    assert stored.ticket_price == Decimal("499.00")
    assert stored.seats_available == 100
