"""Shared test data builders."""

from datetime import UTC, datetime
from decimal import Decimal

from argon2 import PasswordHasher

MISSING_EVENT_ID = 999_999
PASSWORD = "correct horse battery staple"
# Hashed once per test run: Argon2 is deliberately slow.
PASSWORD_HASH = PasswordHasher().hash(PASSWORD)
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


def bearer(user, *, now=NOW):
    """Authorization header with a token for `user`, issued at `now`."""
    from app.services.auth import create_access_token

    return {"Authorization": f"Bearer {create_access_token(user.id, now=now)}"}
