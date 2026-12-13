from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import User


class InvalidCredentialsError(Exception):
    pass


def authenticate_user(session: Session, *, email: str, password: str) -> User:
    return session.scalars(select(User).where(User.email == email.strip().lower())).one()
