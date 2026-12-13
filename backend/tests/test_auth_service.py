import pytest
from argon2 import PasswordHasher

from app.models import User
from app.services.auth import InvalidCredentialsError, authenticate_user

PASSWORD = "correct horse battery staple"
# Hashed once per test run: Argon2 is deliberately slow.
PASSWORD_HASH = PasswordHasher().hash(PASSWORD)


@pytest.fixture
def alice(db_session):
    user = User(email="alice@example.com", password_hash=PASSWORD_HASH)
    db_session.add(user)
    db_session.commit()
    return user


def test_authenticate_user_returns_the_user_for_correct_credentials(db_session, alice):
    user = authenticate_user(db_session, email="  ALICE@example.com ", password=PASSWORD)

    assert user.id == alice.id


@pytest.mark.parametrize(
    ("email", "password"),
    [("nobody@example.com", PASSWORD), ("alice@example.com", "wrong password")],
    ids=["unknown-email", "wrong-password"],
)
def test_authenticate_user_rejects_bad_credentials_with_one_indistinguishable_error(
    db_session, alice, email, password
):
    with pytest.raises(InvalidCredentialsError) as raised:
        authenticate_user(db_session, email=email, password=password)

    assert str(raised.value) == "Invalid email or password."
