from sqlalchemy.orm import Session

from app.models import User


def authenticate_user(session: Session, *, email: str, password: str) -> User:
    raise NotImplementedError
