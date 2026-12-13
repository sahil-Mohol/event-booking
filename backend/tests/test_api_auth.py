import pytest

PASSWORD = "correct horse battery staple"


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
