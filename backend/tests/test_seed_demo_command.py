from contextlib import nullcontext

import pytest
from sqlalchemy import func, select

from app.config import get_settings
from app.models import Event, EventCategory, User
from app.seed_demo import main
from tests.factories import NOW

DEMO_CREDENTIALS = {"demo_admin_email": "admin@demo.test", "demo_admin_password": "demo-pass-123"}


def run(db_session, **settings_overrides):
    settings = get_settings().model_copy(update=DEMO_CREDENTIALS | settings_overrides)
    return main(session_factory=lambda: nullcontext(db_session), settings=settings, now=NOW)


def count(db_session, model):
    return db_session.scalar(select(func.count()).select_from(model))


def test_seed_demo_creates_the_admin_and_six_upcoming_events_in_every_category(db_session):
    assert run(db_session) == 0

    admin = db_session.scalars(select(User)).one()
    assert (admin.email, admin.is_admin) == ("admin@demo.test", True)

    events = db_session.scalars(select(Event)).all()
    assert len(events) == 6
    assert all(event.starts_at > NOW for event in events)
    assert {event.category for event in events} == set(EventCategory)


def test_seed_demo_run_twice_skips_what_already_exists(db_session, capsys):
    run(db_session)
    capsys.readouterr()

    assert run(db_session) == 0

    assert count(db_session, User) == 1
    assert count(db_session, Event) == 6
    assert "skipped" in capsys.readouterr().out.lower()


@pytest.mark.parametrize("missing", ["demo_admin_email", "demo_admin_password"])
def test_seed_demo_without_admin_credentials_fails_clearly(db_session, capsys, missing):
    assert run(db_session, **{missing: None}) == 1

    assert missing.upper() in capsys.readouterr().err
    assert count(db_session, User) == 0
    assert count(db_session, Event) == 0
