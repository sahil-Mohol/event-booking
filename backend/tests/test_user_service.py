from argon2 import PasswordHasher

from app.models import User
from app.services.users import register_user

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
