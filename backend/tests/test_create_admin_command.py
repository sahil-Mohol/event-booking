from contextlib import nullcontext

import pytest
from sqlalchemy import select

from app.create_admin import main
from app.models import User


def run(db_session, *argv):
    """Run the command inside the test's rolled-back session."""
    return main(list(argv), session_factory=lambda: nullcontext(db_session))


def test_create_admin_command_creates_an_admin_and_exits_zero(db_session, capsys):
    exit_code = run(db_session, "Root@Example.com", "s3cret-admin-pass")

    assert exit_code == 0
    admin = db_session.scalars(select(User).where(User.email == "root@example.com")).one()
    assert admin.is_admin is True
    assert "root@example.com" in capsys.readouterr().out


def test_create_admin_command_with_existing_email_exits_one_with_an_error(db_session, capsys):
    run(db_session, "root@example.com", "s3cret-admin-pass")

    exit_code = run(db_session, "ROOT@example.com", "another-pass")

    assert exit_code == 1
    assert "already exists" in capsys.readouterr().err


@pytest.mark.parametrize("argv", [(), ("only-an-email@example.com",)], ids=["no-args", "one-arg"])
def test_create_admin_command_without_email_and_password_shows_usage(db_session, capsys, argv):
    with pytest.raises(SystemExit) as raised:
        run(db_session, *argv)

    assert raised.value.code == 2
    assert "usage" in capsys.readouterr().err.lower()
