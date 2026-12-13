from datetime import datetime

from argon2.exceptions import VerificationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import User
from app.security import password_hasher

# Verified against when the email is unknown, so both failures take similar time.
_DUMMY_HASH = password_hasher.hash("dummy password for timing")


class InvalidCredentialsError(Exception):
    pass


def authenticate_user(session: Session, *, email: str, password: str) -> User:
    user = session.scalars(select(User).where(User.email == email.strip().lower())).one_or_none()
    try:
        password_hasher.verify(user.password_hash if user else _DUMMY_HASH, password)
    except VerificationError:
        raise InvalidCredentialsError("Invalid email or password.") from None
    if user is None:
        raise InvalidCredentialsError("Invalid email or password.")
    return user


def create_access_token(user_id: int, *, now: datetime) -> str:
    raise NotImplementedError
