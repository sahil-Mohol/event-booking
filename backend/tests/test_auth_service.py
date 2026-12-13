import pytest
from argon2 import PasswordHasher

from app.models import User
from app.services.auth import authenticate_user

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
