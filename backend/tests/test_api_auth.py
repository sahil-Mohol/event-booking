import jwt
import pytest
from argon2 import PasswordHasher

from app.config import get_settings
from app.models import User

PASSWORD = "correct horse battery staple"
# Hashed once per test run: Argon2 is deliberately slow.
PASSWORD_HASH = PasswordHasher().hash(PASSWORD)


def register(client, email="alice@example.com", password=PASSWORD):
    return client.post("/api/auth/register", json={"email": email, "password": password})


def test_register_returns_201_with_the_new_regular_user(client):
    response = register(client, email="  Alice@Example.COM ")

    assert response.status_code == 201
    body = response.json()
    assert body == {"id": body["id"], "email": "alice@example.com", "is_admin": False}


def test_register_with_an_existing_email_returns_409(client):
    register(client)

    response = register(client, email="ALICE@example.com")

    assert response.status_code == 409
    assert "alice@example.com" in response.json()["detail"]


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"email": "alice@example.com"},
        {"password": PASSWORD},
        {"email": 5, "password": PASSWORD},
    ],
    ids=["empty", "no-password", "no-email", "email-not-a-string"],
)
def test_register_with_invalid_input_returns_422(client, payload):
    response = client.post("/api/auth/register", json=payload)

    assert response.status_code == 422


@pytest.fixture
def alice(db_session):
    user = User(email="alice@example.com", password_hash=PASSWORD_HASH)
    db_session.add(user)
    db_session.commit()
    return user


def login(client, email, password):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def test_login_returns_a_bearer_token_and_the_user(client, alice):
    response = login(client, " ALICE@example.com", PASSWORD)

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["user"] == {"id": alice.id, "email": "alice@example.com", "is_admin": False}
    claims = jwt.decode(
        body["access_token"],
        get_settings().jwt_secret,
        algorithms=["HS256"],
        options={"verify_exp": False},
    )
    assert claims["sub"] == str(alice.id)


def test_login_unknown_email_and_wrong_password_return_the_same_401(client, alice):
    unknown_email = login(client, "nobody@example.com", PASSWORD)
    wrong_password = login(client, "alice@example.com", "wrong password")

    assert unknown_email.status_code == wrong_password.status_code == 401
    assert unknown_email.json() == wrong_password.json() == {"detail": "Invalid email or password."}


def test_login_without_a_password_returns_422(client):
    response = client.post("/api/auth/login", json={"email": "alice@example.com"})

    assert response.status_code == 422
