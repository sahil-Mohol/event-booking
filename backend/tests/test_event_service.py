import re
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.models import Event
from app.services.events import (
    DuplicateEventCodeError,
    EventNotFoundError,
    InvalidCategoryError,
    InvalidSeatCountError,
    add_seats,
    create_event,
    delete_event,
    list_upcoming_events,
    update_event,
)

MISSING_EVENT_ID = 999_999
NOW = datetime(2027, 1, 1, 12, 0, tzinfo=UTC)


def valid_event_fields(**overrides):
    fields = {
        "code": "EVT-001",
        "name": "Rock Night",
        "venue": "Town Hall",
        "category": "concert",
        "starts_at": datetime(2027, 3, 14, 19, 30, tzinfo=UTC),
        "ticket_price": Decimal("499.00"),
        "seats_available": 100,
    }
    return fields | overrides


def editable_event_fields(**overrides):
    """valid_event_fields minus seats_available, which update_event doesn't accept."""
    fields = valid_event_fields(**overrides)
    del fields["seats_available"]
    return fields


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


def test_create_event_with_existing_code_raises_duplicate_code_error(db_session):
    create_event(db_session, **valid_event_fields(code="EVT-001"))

    with pytest.raises(DuplicateEventCodeError, match="EVT-001"):
        create_event(db_session, **valid_event_fields(code="EVT-001", name="Another Show"))

    events_with_code = db_session.scalar(
        select(func.count()).select_from(Event).where(Event.code == "EVT-001")
    )
    assert events_with_code == 1


def test_create_event_reraises_other_integrity_errors_unchanged(db_session):
    with pytest.raises(IntegrityError) as raised:
        create_event(db_session, **valid_event_fields(name=None))

    assert not isinstance(raised.value, DuplicateEventCodeError)
    assert db_session.scalar(select(func.count()).select_from(Event)) == 0


def test_update_event_saves_the_new_field_values(db_session):
    event = create_event(db_session, **valid_event_fields())

    update_event(
        db_session,
        event.id,
        code="EVT-002",
        name="Jazz Evening",
        venue="Riverside Arena",
        category="theatre",
        starts_at=datetime(2027, 6, 1, 18, 0, tzinfo=UTC),
        ticket_price=Decimal("750.50"),
    )

    db_session.expire_all()  # force the next read to come from the database
    stored = db_session.get(Event, event.id)

    assert stored is not None
    assert stored.code == "EVT-002"
    assert stored.name == "Jazz Evening"
    assert stored.venue == "Riverside Arena"
    assert stored.category == "theatre"
    assert stored.starts_at == datetime(2027, 6, 1, 18, 0, tzinfo=UTC)
    assert stored.ticket_price == Decimal("750.50")
    assert stored.seats_available == 100


def test_update_event_to_another_events_code_raises_duplicate_code_error(db_session):
    create_event(db_session, **valid_event_fields(code="EVT-001"))
    other = create_event(db_session, **valid_event_fields(code="EVT-002"))

    with pytest.raises(DuplicateEventCodeError, match="EVT-001"):
        update_event(db_session, other.id, **editable_event_fields(code="EVT-001"))

    events_with_code = db_session.scalar(
        select(func.count()).select_from(Event).where(Event.code == "EVT-001")
    )
    assert events_with_code == 1

    db_session.expire_all()  # force the next read to come from the database
    assert db_session.get(Event, other.id).code == "EVT-002"


def test_update_event_that_does_not_exist_raises_not_found(db_session):
    with pytest.raises(EventNotFoundError, match=str(MISSING_EVENT_ID)):
        update_event(db_session, MISSING_EVENT_ID, **editable_event_fields())

    assert db_session.scalar(select(func.count()).select_from(Event)) == 0


@pytest.mark.parametrize("category", ["concert", "conference", "sports", "theatre"])
def test_create_event_accepts_each_allowed_category(db_session, category):
    event = create_event(db_session, **valid_event_fields(category=category))

    db_session.expire_all()
    assert db_session.get(Event, event.id).category == category


@pytest.mark.parametrize("category", ["music", "opera", ""])
def test_create_event_with_unknown_category_raises_invalid_category(db_session, category):
    with pytest.raises(InvalidCategoryError, match=re.escape(repr(category))):
        create_event(db_session, **valid_event_fields(category=category))

    assert db_session.scalar(select(func.count()).select_from(Event)) == 0


@pytest.mark.parametrize("category", ["music", "opera", ""])
def test_update_event_with_unknown_category_raises_invalid_category(db_session, category):
    event = create_event(db_session, **valid_event_fields(category="concert"))

    with pytest.raises(InvalidCategoryError, match=re.escape(repr(category))):
        update_event(db_session, event.id, **editable_event_fields(category=category))

    db_session.expire_all()
    assert db_session.get(Event, event.id).category == "concert"


def test_list_upcoming_events_returns_only_events_after_now_soonest_first(db_session):
    for code, starts_at in [
        ("FAR", NOW + timedelta(days=30)),
        ("PAST", NOW - timedelta(days=1)),
        ("NOW", NOW),
        ("SOON", NOW + timedelta(seconds=1)),
        ("NEXT-WEEK", NOW + timedelta(days=7)),
    ]:
        create_event(db_session, **valid_event_fields(code=code, starts_at=starts_at))

    upcoming = list_upcoming_events(db_session, now=NOW)

    assert [event.code for event in upcoming] == ["SOON", "NEXT-WEEK", "FAR"]


def test_list_upcoming_events_includes_sold_out_events(db_session):
    create_event(
        db_session,
        **valid_event_fields(code="SOLD-OUT", starts_at=NOW + timedelta(days=1), seats_available=0),
    )

    upcoming = list_upcoming_events(db_session, now=NOW)

    assert [event.code for event in upcoming] == ["SOLD-OUT"]


def test_delete_event_removes_only_that_event(db_session):
    doomed = create_event(db_session, **valid_event_fields(code="DOOMED"))
    kept = create_event(db_session, **valid_event_fields(code="KEPT"))

    delete_event(db_session, doomed.id)

    db_session.expire_all()
    assert db_session.get(Event, doomed.id) is None
    assert db_session.get(Event, kept.id) is not None


def test_delete_event_that_does_not_exist_raises_not_found(db_session):
    with pytest.raises(EventNotFoundError, match=str(MISSING_EVENT_ID)):
        delete_event(db_session, MISSING_EVENT_ID)


@pytest.mark.parametrize(("seats", "expected_total"), [(1, 101), (25, 125)])
def test_add_seats_increases_seats_available(db_session, seats, expected_total):
    event = create_event(db_session, **valid_event_fields(seats_available=100))

    add_seats(db_session, event.id, seats)

    db_session.expire_all()
    assert db_session.get(Event, event.id).seats_available == expected_total


@pytest.mark.parametrize("seats", [0, -5, 2.5])
def test_add_seats_rejects_anything_but_a_whole_number_of_at_least_one(db_session, seats):
    event = create_event(db_session, **valid_event_fields(seats_available=100))

    with pytest.raises(InvalidSeatCountError, match=re.escape(repr(seats))):
        add_seats(db_session, event.id, seats)

    db_session.expire_all()
    assert db_session.get(Event, event.id).seats_available == 100


def test_add_seats_to_an_event_that_does_not_exist_raises_not_found(db_session):
    with pytest.raises(EventNotFoundError, match=str(MISSING_EVENT_ID)):
        add_seats(db_session, MISSING_EVENT_ID, 10)
