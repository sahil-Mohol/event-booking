from datetime import timedelta

import pytest

from app.models import Event
from app.services.events import create_event
from tests.factories import MISSING_EVENT_ID, NOW, valid_event_fields


@pytest.fixture
def event(db_session):
    return create_event(
        db_session,
        **valid_event_fields(starts_at=NOW + timedelta(days=30), seats_available=100),
    )


def seats_of(db_session, event):
    db_session.expire_all()
    return db_session.get(Event, event.id).seats_available


def book(client, event_id, body, headers):
    return client.post(f"/api/events/{event_id}/book", json=body, headers=headers)


def test_booking_returns_201_with_the_booking_and_an_event_summary(
    client, db_session, user_headers, event
):
    response = book(client, event.id, {"tickets": 3}, user_headers)

    assert response.status_code == 201
    body = response.json()
    assert body == {
        "id": body["id"],
        "tickets": 3,
        "total_price": "1497.00",
        "booked_at": "2027-01-01T12:00:00Z",
        "status": "confirmed",
        "event": {
            "id": event.id,
            "code": "EVT-001",
            "name": "Rock Night",
            "venue": "Town Hall",
            "starts_at": "2027-01-31T12:00:00Z",
        },
    }
    assert seats_of(db_session, event) == 97


def test_booking_without_a_token_returns_401(client, event):
    assert book(client, event.id, {"tickets": 1}, {}).status_code == 401


def test_booking_an_event_that_does_not_exist_returns_404(client, user_headers):
    response = book(client, MISSING_EVENT_ID, {"tickets": 1}, user_headers)

    assert response.status_code == 404
    assert str(MISSING_EVENT_ID) in response.json()["detail"]


def test_booking_more_tickets_than_seats_returns_409(client, db_session, user_headers, event):
    response = book(client, event.id, {"tickets": 101}, user_headers)

    assert response.status_code == 409
    assert seats_of(db_session, event) == 100


def test_booking_an_event_that_has_started_returns_409(client, db_session, user_headers):
    started = create_event(db_session, **valid_event_fields(starts_at=NOW))

    response = book(client, started.id, {"tickets": 1}, user_headers)

    assert response.status_code == 409
    assert "started" in response.json()["detail"]


@pytest.mark.parametrize(
    "body",
    [{"tickets": 0}, {"tickets": -1}, {"tickets": True}, {"tickets": "2"}, {"tickets": 2.0}, {}],
    ids=["zero", "negative", "true", "string", "float", "missing"],
)
def test_booking_an_invalid_ticket_count_returns_422(client, db_session, user_headers, event, body):
    response = book(client, event.id, body, user_headers)

    assert response.status_code == 422
    assert seats_of(db_session, event) == 100
