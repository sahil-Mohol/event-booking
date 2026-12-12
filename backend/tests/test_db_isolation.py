"""Proves the per-test database isolation fixtures work.

Uses a throwaway probe table on its own MetaData, so it never depends on
(or pollutes) the application's models.
"""

import pytest
from sqlalchemy import Column, Integer, MetaData, String, Table, func, insert, select
from sqlalchemy.exc import IntegrityError

probe_metadata = MetaData()

probe = Table(
    "isolation_probe",
    probe_metadata,
    Column("id", Integer, primary_key=True),
    Column("code", String(20), nullable=False, unique=True),
)


@pytest.fixture(scope="module", autouse=True)
def probe_table(engine):
    probe_metadata.create_all(engine)
    yield
    probe_metadata.drop_all(engine)


def count_probe_rows(session) -> int:
    return session.scalar(select(func.count()).select_from(probe))


@pytest.mark.parametrize("run", [1, 2])
def test_committed_rows_do_not_leak_into_the_next_test(db_session, run):
    db_session.execute(insert(probe).values(code=f"RUN-{run}"))
    db_session.commit()

    assert count_probe_rows(db_session) == 1


def test_session_stays_usable_after_integrity_error_and_rollback(db_session):
    db_session.execute(insert(probe).values(code="DUP"))
    db_session.commit()

    with pytest.raises(IntegrityError):
        db_session.execute(insert(probe).values(code="DUP"))
    db_session.rollback()

    db_session.execute(insert(probe).values(code="OTHER"))
    db_session.commit()

    assert count_probe_rows(db_session) == 2
