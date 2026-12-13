import re
from datetime import timedelta
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from app.models import Booking, Event, User
from app.services.bookings import (
    BookingAlreadyCancelledError,
    BookingNotFoundError,
    BookingNotOwnedError,
    EventAlreadyStartedError,
    InvalidTicketCountError,
    NotEnoughSeatsError,
    book_tickets,
    cancel_booking,
    list_user_bookings,
)
from app.services.events import (
    EventHasBookingsError,
    EventNotFoundError,
    create_event,
    delete_event,
    update_event,
)
from tests.factories import MISSING_EVENT_ID, NOW, editable_event_fields, valid_event_fields


@pytest.fixture
def user(db_session):
    # Created directly: register_user's Argon2 hashing is deliberately slow.
    user = User(email="bob@example.com", password_hash="not-a-real-hash")
    db_session.add(user)
    db_session.commit()
    return user


@pytest.fixture
def event(db_session):
    return create_event(
        db_session,
        **valid_event_fields(
            starts_at=NOW + timedelta(days=30),
            ticket_price=Decimal("499.00"),
            seats_available=100,
        ),
    )


def seats_left(db_session, event):
    db_session.expire_all()  # force the next read to come from the database
    return db_session.get(Event, event.id).seats_available


def test_book_tickets_stores_a_confirmed_booking_and_decreases_seats(db_session, user, event):
    booking = book_tickets(db_session, user_id=user.id, event_id=event.id, tickets=3, now=NOW)

    assert booking.id is not None
    assert seats_left(db_session, event) == 97

    stored = db_session.get(Booking, booking.id)
    assert stored.user_id == user.id
    assert stored.event_id == event.id
    assert stored.tickets == 3
    assert stored.total_price == Decimal("1497.00")
    assert stored.booked_at == NOW
    assert stored.status == "confirmed"


def booking_count(db_session):
    return db_session.scalar(select(func.count()).select_from(Booking))


@pytest.mark.parametrize("tickets", [0, -1, 2.5, True, "2"])
def test_book_tickets_rejects_anything_but_a_whole_number_of_at_least_one(
    db_session, user, event, tickets
):
    with pytest.raises(InvalidTicketCountError, match=re.escape(repr(tickets))):
        book_tickets(db_session, user_id=user.id, event_id=event.id, tickets=tickets, now=NOW)

    assert seats_left(db_session, event) == 100
    assert booking_count(db_session) == 0


@pytest.mark.parametrize(("seats_available", "tickets"), [(100, 101), (0, 1)])
def test_book_tickets_rejects_more_tickets_than_seats_available(
    db_session, user, seats_available, tickets
):
    event = create_event(
        db_session,
        **valid_event_fields(starts_at=NOW + timedelta(days=30), seats_available=seats_available),
    )

    with pytest.raises(NotEnoughSeatsError, match=str(tickets)):
        book_tickets(db_session, user_id=user.id, event_id=event.id, tickets=tickets, now=NOW)

    assert seats_left(db_session, event) == seats_available
    assert booking_count(db_session) == 0


def test_book_tickets_can_take_every_remaining_seat(db_session, user, event):
    book_tickets(db_session, user_id=user.id, event_id=event.id, tickets=100, now=NOW)

    assert seats_left(db_session, event) == 0


@pytest.mark.parametrize(
    "starts_at", [NOW - timedelta(days=1), NOW], ids=["already-passed", "starting-now"]
)
def test_book_tickets_rejects_an_event_that_has_already_started(db_session, user, starts_at):
    event = create_event(db_session, **valid_event_fields(starts_at=starts_at))

    with pytest.raises(EventAlreadyStartedError, match=str(event.id)):
        book_tickets(db_session, user_id=user.id, event_id=event.id, tickets=1, now=NOW)

    assert seats_left(db_session, event) == 100
    assert booking_count(db_session) == 0


@pytest.fixture
def booking(db_session, user, event):
    return book_tickets(db_session, user_id=user.id, event_id=event.id, tickets=3, now=NOW)


def test_cancel_booking_marks_it_cancelled_and_returns_its_seats(db_session, user, event, booking):
    assert seats_left(db_session, event) == 97

    cancel_booking(db_session, booking_id=booking.id, user_id=user.id, now=NOW)

    assert seats_left(db_session, event) == 100
    assert db_session.get(Booking, booking.id).status == "cancelled"


def test_cancel_booking_by_another_user_is_refused(db_session, event, booking):
    other_user = User(email="eve@example.com", password_hash="not-a-real-hash")
    db_session.add(other_user)
    db_session.commit()

    with pytest.raises(BookingNotOwnedError, match=str(booking.id)):
        cancel_booking(db_session, booking_id=booking.id, user_id=other_user.id, now=NOW)

    assert seats_left(db_session, event) == 97
    assert db_session.get(Booking, booking.id).status == "confirmed"


@pytest.mark.parametrize(
    "after_start", [timedelta(0), timedelta(days=1)], ids=["at-start", "after-start"]
)
def test_cancel_booking_once_the_event_has_started_is_refused(
    db_session, user, event, booking, after_start
):
    with pytest.raises(EventAlreadyStartedError, match=str(event.id)):
        cancel_booking(
            db_session, booking_id=booking.id, user_id=user.id, now=event.starts_at + after_start
        )

    assert seats_left(db_session, event) == 97
    assert db_session.get(Booking, booking.id).status == "confirmed"


def test_cancel_booking_twice_is_refused_and_returns_seats_only_once(
    db_session, user, event, booking
):
    cancel_booking(db_session, booking_id=booking.id, user_id=user.id, now=NOW)

    with pytest.raises(BookingAlreadyCancelledError, match=str(booking.id)):
        cancel_booking(db_session, booking_id=booking.id, user_id=user.id, now=NOW)

    assert seats_left(db_session, event) == 100
    assert db_session.get(Booking, booking.id).status == "cancelled"


@pytest.mark.parametrize("cancel_first", [False, True], ids=["confirmed", "cancelled"])
def test_delete_event_with_any_booking_is_refused(db_session, user, event, booking, cancel_first):
    if cancel_first:
        cancel_booking(db_session, booking_id=booking.id, user_id=user.id, now=NOW)

    with pytest.raises(EventHasBookingsError, match=str(event.id)):
        delete_event(db_session, event.id)

    db_session.expire_all()
    assert db_session.get(Event, event.id) is not None
    assert db_session.get(Booking, booking.id) is not None


def test_changing_the_event_price_after_booking_keeps_the_booking_total(db_session, event, booking):
    update_event(db_session, event.id, **editable_event_fields(ticket_price=Decimal("999.00")))

    db_session.expire_all()
    assert db_session.get(Booking, booking.id).total_price == Decimal("1497.00")


def test_book_tickets_for_an_event_that_does_not_exist_raises_not_found(db_session, user):
    with pytest.raises(EventNotFoundError, match=str(MISSING_EVENT_ID)):
        book_tickets(db_session, user_id=user.id, event_id=MISSING_EVENT_ID, tickets=1, now=NOW)

    assert booking_count(db_session) == 0


def test_cancel_booking_that_does_not_exist_raises_not_found(db_session, user):
    missing_booking_id = 999_999

    with pytest.raises(BookingNotFoundError, match=str(missing_booking_id)):
        cancel_booking(db_session, booking_id=missing_booking_id, user_id=user.id, now=NOW)


def test_list_user_bookings_returns_only_their_bookings_newest_first_including_cancelled(
    db_session, user, event
):
    other_user = User(email="eve@example.com", password_hash="not-a-real-hash")
    db_session.add(other_user)
    db_session.commit()

    def book_at(owner, minutes_after_now):
        return book_tickets(
            db_session,
            user_id=owner.id,
            event_id=event.id,
            tickets=1,
            now=NOW + timedelta(minutes=minutes_after_now),
        )

    first = book_at(user, 0)
    book_at(other_user, 5)
    second = book_at(user, 10)
    third = book_at(user, 20)
    cancel_booking(db_session, booking_id=second.id, user_id=user.id, now=NOW)

    bookings = list_user_bookings(db_session, user.id)

    assert [b.id for b in bookings] == [third.id, second.id, first.id]
    assert bookings[1].status == "cancelled"
