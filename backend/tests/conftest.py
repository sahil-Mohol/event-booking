import os
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.config import Settings, get_settings


def _point_app_at_test_database() -> None:
    """Make every part of the app use the test database, and refuse anything else.

    Runs before app.db is imported, because app.db builds its engine at import time.
    """
    test_url = Settings(jwt_secret="unused").test_database_url
    if not test_url:
        pytest.exit("TEST_DATABASE_URL is not set (see .env.example).", returncode=2)

    database_name = make_url(test_url).database or ""
    if not database_name.endswith("_test"):
        pytest.exit(
            f"Refusing to run: test database {database_name!r} does not end in '_test'.",
            returncode=2,
        )

    os.environ["DATABASE_URL"] = test_url
    # Tests sign tokens with a fixed secret of their own, never the real one in .env.
    os.environ["JWT_SECRET"] = "test-only-jwt-secret-that-is-at-least-32-bytes-long"
    get_settings.cache_clear()


_point_app_at_test_database()

# These imports must come after the redirect above.
import app.models  # noqa: E402, F401  (registers every table on Base.metadata)
from app.api.deps import get_now  # noqa: E402
from app.db import Base, SessionLocal, get_db  # noqa: E402
from app.db import engine as app_engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import User  # noqa: E402
from tests.factories import NOW, PASSWORD_HASH, bearer  # noqa: E402


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    """The app's own engine, now on the test database, with a fresh schema per run."""
    assert (app_engine.url.database or "").endswith("_test")

    Base.metadata.drop_all(app_engine)
    Base.metadata.create_all(app_engine)
    yield app_engine
    app_engine.dispose()


@pytest.fixture
def db_session(engine: Engine) -> Iterator[Session]:
    """A session whose work is all undone after the test, even what it commits.

    The outer transaction is never committed. The session runs inside it on a
    SAVEPOINT, so session.commit() / session.rollback() in the code under test
    behave normally without ending the outer transaction.
    """
    connection = engine.connect()
    outer_transaction = connection.begin()
    session = SessionLocal(bind=connection, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
        outer_transaction.rollback()
        connection.close()


@pytest.fixture
def client(db_session: Session) -> Iterator[TestClient]:
    """TestClient whose requests use the test's db_session and a clock fixed at NOW."""

    def override_get_db() -> Iterator[Session]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_now] = lambda: NOW
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


def _add_user(db_session: Session, email: str, *, is_admin: bool) -> User:
    user = User(email=email, password_hash=PASSWORD_HASH, is_admin=is_admin)
    db_session.add(user)
    db_session.commit()
    return user


@pytest.fixture
def regular_user(db_session: Session) -> User:
    return _add_user(db_session, "user@example.com", is_admin=False)


@pytest.fixture
def admin_user(db_session: Session) -> User:
    return _add_user(db_session, "admin@example.com", is_admin=True)


@pytest.fixture
def user_headers(regular_user: User) -> dict[str, str]:
    return bearer(regular_user)


@pytest.fixture
def admin_headers(admin_user: User) -> dict[str, str]:
    return bearer(admin_user)
