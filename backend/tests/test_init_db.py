from fastapi.testclient import TestClient
from sqlalchemy import inspect

import app.main
from app.db import Base, init_db

TABLES = {"events", "users", "bookings"}


def test_init_db_creates_all_tables(db_session):
    # Postgres DDL is transactional: all of this is rolled back after the test.
    connection = db_session.connection()
    Base.metadata.drop_all(connection)
    assert TABLES.isdisjoint(inspect(connection).get_table_names())

    init_db(connection)

    assert TABLES <= set(inspect(connection).get_table_names())


def test_app_startup_initialises_the_database(monkeypatch):
    calls = []
    monkeypatch.setattr(app.main, "init_db", lambda: calls.append("init_db"))

    with TestClient(app.main.app):
        pass

    assert calls == ["init_db"]
