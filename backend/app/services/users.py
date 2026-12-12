from argon2 import PasswordHasher
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import USER_EMAIL_UNIQUE_CONSTRAINT, User

_password_hasher = PasswordHasher()


class DuplicateEmailError(Exception):
    pass


def _violated_constraint(error: IntegrityError) -> str | None:
    """Name of the constraint Postgres reported, if the driver exposes it."""
    diag = getattr(error.orig, "diag", None)
    return getattr(diag, "constraint_name", None)


def register_user(session: Session, *, email: str, password: str) -> User:
    normalised_email = email.strip().lower()
    user = User(
        email=normalised_email,
        password_hash=_password_hasher.hash(password),
        is_admin=False,
    )
    session.add(user)
    try:
        session.commit()
    except IntegrityError as error:
        session.rollback()
        if _violated_constraint(error) == USER_EMAIL_UNIQUE_CONSTRAINT:
            raise DuplicateEmailError(
                f"A user with email {normalised_email!r} already exists."
            ) from error
        raise
    return user
