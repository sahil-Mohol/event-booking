from datetime import timedelta

import jwt
import pytest
from argon2 import PasswordHasher

from app.config import get_settings
from app.models import User
from app.services.auth import (
    InvalidAccessTokenError,
    InvalidCredentialsError,
    authenticate_user,
    create_access_token,
    user_id_from_token,
)
from tests.factories import NOW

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


def test_create_access_token_is_hs256_with_user_id_and_60_minute_expiry():
    token = create_access_token(42, now=NOW)

    assert jwt.get_unverified_header(token)["alg"] == "HS256"
    claims = jwt.decode(
        token,
        get_settings().jwt_secret,
        algorithms=["HS256"],
        options={"verify_exp": False},
    )
    assert claims["sub"] == "42"
    assert claims["exp"] == int((NOW + timedelta(minutes=60)).timestamp())


def signed(claims, secret=None):
    return jwt.encode(claims, secret or get_settings().jwt_secret, algorithm="HS256")


def test_user_id_from_token_reads_back_a_valid_token():
    token = create_access_token(42, now=NOW)

    assert user_id_from_token(token, now=NOW + timedelta(minutes=59)) == 42


EXPIRES = int((NOW + timedelta(minutes=60)).timestamp())


@pytest.mark.parametrize(
    ("token", "now"),
    [
        pytest.param(
            signed({"sub": "42", "exp": EXPIRES}), NOW + timedelta(minutes=60), id="expired"
        ),
        pytest.param(
            signed({"sub": "42", "exp": EXPIRES}, secret="another-secret-that-is-32-bytes-long!"),
            NOW,
            id="wrong-signature",
        ),
        pytest.param("not-a-jwt", NOW, id="garbage"),
        pytest.param(signed({"exp": EXPIRES}), NOW, id="no-sub"),
        pytest.param(signed({"sub": "42"}), NOW, id="no-exp"),
        pytest.param(signed({"sub": "alice", "exp": EXPIRES}), NOW, id="non-numeric-sub"),
    ],
)
def test_user_id_from_token_rejects_invalid_tokens(token, now):
    with pytest.raises(InvalidAccessTokenError):
        user_id_from_token(token, now=now)
