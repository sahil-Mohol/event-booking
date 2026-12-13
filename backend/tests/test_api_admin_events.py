from datetime import timedelta

import pytest
from sqlalchemy import select

from app.models import Event
from app.services.bookings import book_tickets
from app.services.events import create_event
from tests.factories import MISSING_EVENT_ID, NOW, valid_event_fields

VALID_EVENT = {
    "code": "EVT-001",
    "name": "Rock Night",
    "venue": "Town Hall",
    "category": "concert",
    "starts_at": "2027-03-14T19:30:00Z",
    "ticket_price": "499.00",
    "seats_available": 100,
}


def event_payload(**overrides):
    return VALID_EVENT | overrides


def test_admin_creates_an_event_and_gets_201(client, db_session, admin_headers):
    response = client.post(
        "/api/events", json=event_payload(code="  EVT-001 "), headers=admin_headers
    )

    assert response.status_code == 201
    body = response.json()
    assert body == VALID_EVENT | {"id": body["id"]}
    assert db_session.scalars(select(Event)).one().code == "EVT-001"


def test_creating_an_event_as_a_regular_user_returns_403(client, user_headers):
    response = client.post("/api/events", json=event_payload(), headers=user_headers)

    assert response.status_code == 403


def test_creating_an_event_without_a_token_returns_401(client):
    assert client.post("/api/events", json=event_payload()).status_code == 401


def test_creating_an_event_with_an_existing_code_returns_409(client, admin_headers):
    client.post("/api/events", json=event_payload(), headers=admin_headers)

    response = client.post("/api/events", json=event_payload(name="Another"), headers=admin_headers)

    assert response.status_code == 409
    assert "EVT-001" in response.json()["detail"]


@pytest.mark.parametrize(
    "overrides",
    [
        pytest.param({"category": "music"}, id="unknown-category"),
        pytest.param({"starts_at": "2027-03-14T19:30:00"}, id="naive-datetime"),
        pytest.param({"ticket_price": "-1.00"}, id="negative-price"),
        pytest.param({"ticket_price": "4.999"}, id="three-decimal-price"),
        pytest.param({"seats_available": 0}, id="zero-seats"),
        pytest.param({"seats_available": True}, id="seats-true"),
        pytest.param({"seats_available": "2"}, id="seats-string"),
        pytest.param({"seats_available": 2.0}, id="seats-float"),
        pytest.param({"code": "   "}, id="blank-code"),
        pytest.param({"name": ""}, id="empty-name"),
        pytest.param({"venue": "x" * 201}, id="venue-too-long"),
    ],
)
def test_creating_an_event_with_invalid_input_returns_422(
    client, db_session, admin_headers, overrides
):
    response = client.post("/api/events", json=event_payload(**overrides), headers=admin_headers)

    assert response.status_code == 422
    assert db_session.scalars(select(Event)).first() is None


UPDATE = {k: v for k, v in VALID_EVENT.items() if k != "seats_available"} | {
    "code": "EVT-002",
    "name": "Jazz Evening",
    "category": "theatre",
    "ticket_price": "750.50",
}


@pytest.fixture
def event(db_session):
    return create_event(db_session, **valid_event_fields())


def test_admin_updates_an_event_and_seats_stay_unchanged(client, admin_headers, event):
    response = client.put(f"/api/events/{event.id}", json=UPDATE, headers=admin_headers)

    assert response.status_code == 200
    assert response.json() == UPDATE | {"id": event.id, "seats_available": 100}


def test_updating_an_event_as_a_regular_user_returns_403(client, user_headers, event):
    response = client.put(f"/api/events/{event.id}", json=UPDATE, headers=user_headers)

    assert response.status_code == 403


def test_updating_an_event_that_does_not_exist_returns_404(client, admin_headers):
    response = client.put(f"/api/events/{MISSING_EVENT_ID}", json=UPDATE, headers=admin_headers)

    assert response.status_code == 404


def test_updating_an_event_to_an_existing_code_returns_409(
    client, db_session, admin_headers, event
):
    create_event(db_session, **valid_event_fields(code="EVT-002"))

    response = client.put(f"/api/events/{event.id}", json=UPDATE, headers=admin_headers)

    assert response.status_code == 409


@pytest.mark.parametrize(
    "overrides",
    [
        pytest.param({"seats_available": 250}, id="seats-not-editable"),
        pytest.param({"category": "music"}, id="unknown-category"),
        pytest.param({"starts_at": "2027-06-01T18:00:00"}, id="naive-datetime"),
        pytest.param({"name": "  "}, id="blank-name"),
    ],
)
def test_updating_an_event_with_invalid_input_returns_422(client, admin_headers, event, overrides):
    response = client.put(f"/api/events/{event.id}", json=UPDATE | overrides, headers=admin_headers)

    assert response.status_code == 422


def test_admin_deletes_an_event_and_gets_204(client, db_session, admin_headers, event):
    response = client.delete(f"/api/events/{event.id}", headers=admin_headers)

    assert response.status_code == 204
    db_session.expire_all()
    assert db_session.get(Event, event.id) is None


def test_deleting_an_event_as_a_regular_user_returns_403(client, user_headers, event):
    assert client.delete(f"/api/events/{event.id}", headers=user_headers).status_code == 403


def test_deleting_an_event_that_does_not_exist_returns_404(client, admin_headers):
    response = client.delete(f"/api/events/{MISSING_EVENT_ID}", headers=admin_headers)

    assert response.status_code == 404


def test_deleting_an_event_with_bookings_returns_409(
    client, db_session, admin_headers, regular_user
):
    event = create_event(db_session, **valid_event_fields(starts_at=NOW + timedelta(days=30)))
    book_tickets(db_session, user_id=regular_user.id, event_id=event.id, tickets=1, now=NOW)

    response = client.delete(f"/api/events/{event.id}", headers=admin_headers)

    assert response.status_code == 409
    assert "bookings" in response.json()["detail"]


def seats_of(db_session, event):
    db_session.expire_all()
    return db_session.get(Event, event.id).seats_available


def test_admin_adds_seats_and_gets_the_updated_event(client, db_session, admin_headers, event):
    response = client.post(
        f"/api/events/{event.id}/add-seats", json={"seats": 25}, headers=admin_headers
    )

    assert response.status_code == 200
    assert response.json()["seats_available"] == 125
    assert seats_of(db_session, event) == 125


def test_adding_seats_as_a_regular_user_returns_403(client, db_session, user_headers, event):
    response = client.post(
        f"/api/events/{event.id}/add-seats", json={"seats": 25}, headers=user_headers
    )

    assert response.status_code == 403
    assert seats_of(db_session, event) == 100


def test_adding_seats_to_an_event_that_does_not_exist_returns_404(client, admin_headers):
    response = client.post(
        f"/api/events/{MISSING_EVENT_ID}/add-seats", json={"seats": 5}, headers=admin_headers
    )

    assert response.status_code == 404
    assert str(MISSING_EVENT_ID) in response.json()["detail"]


@pytest.mark.parametrize(
    "body",
    [{"seats": 0}, {"seats": -1}, {"seats": True}, {"seats": "2"}, {"seats": 2.0}, {}],
    ids=["zero", "negative", "true", "string", "float", "missing"],
)
def test_adding_an_invalid_seat_count_returns_422(client, db_session, admin_headers, event, body):
    response = client.post(f"/api/events/{event.id}/add-seats", json=body, headers=admin_headers)

    assert response.status_code == 422
    assert seats_of(db_session, event) == 100
