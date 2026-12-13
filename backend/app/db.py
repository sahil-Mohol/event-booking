from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings


class Base(DeclarativeBase):
    pass


engine = create_engine(get_settings().database_url, pool_pre_ping=True)

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    with SessionLocal() as session:
        yield session


def commit_translating_violation(session: Session, constraint: str, error: Exception) -> None:
    """Commit; on an IntegrityError roll back, and raise `error` if `constraint` was violated.

    Any other integrity error is re-raised unchanged.
    """
    try:
        session.commit()
    except IntegrityError as integrity_error:
        session.rollback()
        diag = getattr(integrity_error.orig, "diag", None)
        if getattr(diag, "constraint_name", None) == constraint:
            raise error from integrity_error
        raise


def init_db(bind=engine) -> None:
    """Create any missing tables. The project uses create_all instead of migrations."""
    import app.models  # noqa: F401  (registers every table on Base.metadata)

    Base.metadata.create_all(bind)
