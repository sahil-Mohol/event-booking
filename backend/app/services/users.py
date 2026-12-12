from sqlalchemy.orm import Session


def register_user(session: Session, *, email: str, password: str):
    raise NotImplementedError
