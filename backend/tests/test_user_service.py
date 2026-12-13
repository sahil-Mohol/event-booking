import pytest
from argon2 import PasswordHasher
from sqlalchemy import func, select

from app.models import User
from app.services.users import DuplicateEmailError, create_admin, register_user

PASSWORD = "correct horse battery staple"


def test_register_user_stores_a_regular_user_with_normalised_email_and_hashed_password(
    db_session,
):
    user = register_user(db_session, email="  Alice@Example.COM ", password=PASSWORD)

    assert user.id is not None

    db_session.expire_all()  # force the next read to come from the database
    stored = db_session.get(User, user.id)

    assert stored is not None
    assert stored.email == "alice@example.com"
    assert stored.is_admin is False
    assert PASSWORD not in stored.password_hash
    assert PasswordHasher().verify(stored.password_hash, PASSWORD)


@pytest.mark.parametrize(
    "second_email", ["alice@example.com", "ALICE@Example.com", "  alice@example.com  "]
)
def test_register_user_with_existing_email_raises_duplicate_email_error(db_session, second_email):
    register_user(db_session, email="alice@example.com", password=PASSWORD)

    with pytest.raises(DuplicateEmailError, match="alice@example.com"):
        register_user(db_session, email=second_email, password="another password")

    assert db_session.scalar(select(func.count()).select_from(User)) == 1


def test_create_admin_stores_an_admin_with_normalised_email_and_hashed_password(db_session):
    admin = create_admin(db_session, email=" Root@Example.com ", password=PASSWORD)

    db_session.expire_all()
    stored = db_session.get(User, admin.id)

    assert stored.email == "root@example.com"
    assert stored.is_admin is True
    assert PasswordHasher().verify(stored.password_hash, PASSWORD)


def test_create_admin_with_existing_email_raises_duplicate_email_error(db_session):
    register_user(db_session, email="root@example.com", password=PASSWORD)

    with pytest.raises(DuplicateEmailError, match="root@example.com"):
        create_admin(db_session, email="ROOT@example.com", password=PASSWORD)

    assert db_session.scalar(select(func.count()).select_from(User)) == 1
