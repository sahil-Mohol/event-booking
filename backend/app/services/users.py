from argon2 import PasswordHasher
from sqlalchemy.orm import Session

from app.models import User

_password_hasher = PasswordHasher()


class DuplicateEmailError(Exception):
    pass


def register_user(session: Session, *, email: str, password: str) -> User:
    user = User(
        email=email.strip().lower(),
        password_hash=_password_hasher.hash(password),
        is_admin=False,
    )
    session.add(user)
    session.commit()
    return user
