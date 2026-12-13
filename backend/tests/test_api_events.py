from datetime import timedelta

import pytest

from app.services.events import create_event
from tests.factories import NOW, bearer, valid_event_fields


def test_list_events_returns_upcoming_events_soonest_first(client, db_session, user_headers):
    create_event(db_session, **valid_event_fields(code="LATER", starts_at=NOW + timedelta(days=9)))
    create_event(db_session, **valid_event_fields(code="PAST", starts_at=NOW - timedelta(days=1)))
    soon = create_event(
        db_session, **valid_event_fields(code="SOON", starts_at=NOW + timedelta(days=2))
    )

    response = client.get("/api/events", headers=user_headers)

    assert response.status_code == 200
    body = response.json()
    assert [event["code"] for event in body] == ["SOON", "LATER"]
    assert body[0] == {
        "id": soon.id,
        "code": "SOON",
        "name": "Rock Night",
        "venue": "Town Hall",
        "category": "concert",
        "starts_at": "2027-01-03T12:00:00Z",
        "ticket_price": "499.00",
        "seats_available": 100,
    }


@pytest.mark.parametrize(
    "headers",
    [
        pytest.param({}, id="no-header"),
        pytest.param({"Authorization": "Bearer not-a-jwt"}, id="garbage-token"),
        pytest.param({"Authorization": "Basic dXNlcjpwYXNz"}, id="wrong-scheme"),
    ],
)
def test_event_reads_without_a_valid_token_return_401(client, headers):
    response = client.get("/api/events", headers=headers)

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_an_expired_token_returns_401(client, regular_user):
    headers = bearer(regular_user, now=NOW - timedelta(minutes=61))

    assert client.get("/api/events", headers=headers).status_code == 401


def test_a_token_for_a_deleted_user_returns_401(client, db_session, regular_user):
    headers = bearer(regular_user)
    db_session.delete(regular_user)
    db_session.commit()

    assert client.get("/api/events", headers=headers).status_code == 401
