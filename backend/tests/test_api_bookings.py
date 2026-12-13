from datetime import timedelta

import pytest

from app.models import Event, User
from app.services.bookings import book_tickets
from app.services.events import create_event
from tests.factories import MISSING_EVENT_ID, NOW, PASSWORD_HASH, bearer, valid_event_fields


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


@pytest.fixture
def booking(db_session, regular_user, event):
    return book_tickets(db_session, user_id=regular_user.id, event_id=event.id, tickets=3, now=NOW)


def cancel(client, booking_id, headers):
    return client.post(f"/api/bookings/{booking_id}/cancel", headers=headers)


def test_owner_cancels_a_booking_and_seats_return(client, db_session, user_headers, event, booking):
    response = cancel(client, booking.id, user_headers)

    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"
    assert response.json()["event"]["id"] == event.id
    assert seats_of(db_session, event) == 100


def test_cancelling_someone_elses_booking_returns_403(client, db_session, event, booking):
    other = User(email="eve@example.com", password_hash=PASSWORD_HASH)
    db_session.add(other)
    db_session.commit()

    response = cancel(client, booking.id, bearer(other))

    assert response.status_code == 403
    assert seats_of(db_session, event) == 97


def test_cancelling_a_booking_that_does_not_exist_returns_404(client, user_headers):
    response = cancel(client, 999_999, user_headers)

    assert response.status_code == 404
    assert "999999" in response.json()["detail"]


def test_cancelling_after_the_event_started_returns_409(client, db_session, regular_user):
    started = create_event(db_session, **valid_event_fields(starts_at=NOW - timedelta(days=1)))
    past_booking = book_tickets(
        db_session,
        user_id=regular_user.id,
        event_id=started.id,
        tickets=1,
        now=NOW - timedelta(days=2),
    )

    response = cancel(client, past_booking.id, bearer(regular_user))

    assert response.status_code == 409
    assert "started" in response.json()["detail"]


def test_cancelling_twice_returns_409(client, db_session, user_headers, event, booking):
    cancel(client, booking.id, user_headers)

    response = cancel(client, booking.id, user_headers)

    assert response.status_code == 409
    assert seats_of(db_session, event) == 100


def test_cancelling_without_a_token_returns_401(client, booking):
    assert cancel(client, booking.id, {}).status_code == 401


def test_my_bookings_lists_only_mine_newest_first_including_cancelled(
    client, db_session, regular_user, user_headers, event
):
    other = User(email="eve@example.com", password_hash=PASSWORD_HASH)
    db_session.add(other)
    db_session.commit()
    older = book_tickets(db_session, user_id=regular_user.id, event_id=event.id, tickets=1, now=NOW)
    book_tickets(db_session, user_id=other.id, event_id=event.id, tickets=1, now=NOW)
    newer = book_tickets(
        db_session,
        user_id=regular_user.id,
        event_id=event.id,
        tickets=2,
        now=NOW + timedelta(hours=1),
    )
    cancel(client, older.id, user_headers)

    response = client.get("/api/bookings/me", headers=user_headers)

    assert response.status_code == 200
    body = response.json()
    assert [(b["id"], b["status"]) for b in body] == [
        (newer.id, "confirmed"),
        (older.id, "cancelled"),
    ]
    assert body[0]["event"]["code"] == "EVT-001"


def test_my_bookings_without_a_token_returns_401(client):
    assert client.get("/api/bookings/me").status_code == 401
