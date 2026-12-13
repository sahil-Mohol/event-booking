from datetime import timedelta
from decimal import Decimal

import pytest

from app.services.events import create_event
from tests.factories import MISSING_EVENT_ID, NOW, bearer, valid_event_fields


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


@pytest.fixture
def searchable(db_session):
    for code, name, category, days, price in [
        ("ROCK", "Rock Night", "concert", 5, "500.00"),
        ("JAZZ", "Jazz Night", "concert", 10, "300.00"),
        ("CUP", "Cup Final", "sports", 10, "800.00"),
    ]:
        create_event(
            db_session,
            **valid_event_fields(
                code=code,
                name=name,
                category=category,
                starts_at=NOW + timedelta(days=days),
                ticket_price=Decimal(price),
            ),
        )


def test_search_events_passes_every_filter_through(client, user_headers, searchable):
    params = {
        "name": "NIGHT",
        "venue": "town",
        "category": "concert",
        "date_from": "2027-01-06",
        "date_to": "2027-01-11",
        "min_price": "100",
        "max_price": "400",
    }

    response = client.get("/api/events/search", params=params, headers=user_headers)

    assert response.status_code == 200
    assert [event["code"] for event in response.json()] == ["JAZZ"]


@pytest.mark.parametrize(
    "params",
    [
        pytest.param({"category": "music"}, id="unknown-category"),
        pytest.param({"min_price": "500", "max_price": "100"}, id="inverted-price-range"),
        pytest.param({"date_from": "2027-02-01", "date_to": "2027-01-01"}, id="inverted-dates"),
        pytest.param({"date_from": "next tuesday"}, id="not-a-date"),
        pytest.param({"min_price": "cheap"}, id="not-a-price"),
    ],
)
def test_search_events_with_invalid_filters_returns_422(client, user_headers, params):
    response = client.get("/api/events/search", params=params, headers=user_headers)

    assert response.status_code == 422


def test_search_events_requires_a_login(client):
    assert client.get("/api/events/search").status_code == 401


def test_get_event_returns_the_event(client, db_session, user_headers):
    event = create_event(db_session, **valid_event_fields())

    response = client.get(f"/api/events/{event.id}", headers=user_headers)

    assert response.status_code == 200
    assert response.json()["code"] == "EVT-001"


def test_get_event_that_does_not_exist_returns_404(client, user_headers):
    response = client.get(f"/api/events/{MISSING_EVENT_ID}", headers=user_headers)

    assert response.status_code == 404
    assert str(MISSING_EVENT_ID) in response.json()["detail"]


def test_get_event_with_a_non_numeric_id_returns_422(client, user_headers):
    assert client.get("/api/events/abc", headers=user_headers).status_code == 422
