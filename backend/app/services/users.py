from sqlalchemy.orm import Session

from app.db import commit_translating_violation
from app.models import USER_EMAIL_UNIQUE_CONSTRAINT, User
from app.security import password_hasher


class DuplicateEmailError(Exception):
    pass


def register_user(session: Session, *, email: str, password: str) -> User:
    normalised_email = email.strip().lower()
    user = User(
        email=normalised_email,
        password_hash=password_hasher.hash(password),
        is_admin=False,
    )
    session.add(user)
    commit_translating_violation(
        session,
        USER_EMAIL_UNIQUE_CONSTRAINT,
        DuplicateEmailError(f"A user with email {normalised_email!r} already exists."),
    )
    return user


def create_admin(session: Session, *, email: str, password: str) -> User:
    normalised_email = email.strip().lower()
    user = User(
        email=normalised_email,
        password_hash=password_hasher.hash(password),
        is_admin=True,
    )
    session.add(user)
    commit_translating_violation(
        session,
        USER_EMAIL_UNIQUE_CONSTRAINT,
        DuplicateEmailError(f"A user with email {normalised_email!r} already exists."),
    )
    return user
