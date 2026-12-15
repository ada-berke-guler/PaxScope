"""E8 calibration test against the real database.

Skipped when no database is reachable or fact_flight is empty, so the unit
tests still run anywhere. The "full-load" CI job (started by hand) loads the real
data first and runs it there.
"""

import pytest
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from etl.db import get_engine
from etl.synthetic.load import check_calibration


@pytest.fixture(scope="module")
def conn():
    try:
        engine = get_engine()
        with engine.connect() as c:
            if not c.execute(text("SELECT to_regclass('fact_flight')")).scalar():
                pytest.skip("fact_flight does not exist")
            if not c.execute(text("SELECT EXISTS (SELECT 1 FROM fact_flight)")).scalar():
                pytest.skip("fact_flight is empty")
            yield c
    except (OperationalError, RuntimeError) as exc:
        pytest.skip(f"no database: {exc}")


def test_every_route_month_matches_eurostat(conn):
    bad = check_calibration(conn)
    assert bad.empty, f"{len(bad)} route-months differ from Eurostat:\n{bad.head()}"


def test_no_flight_overbooked(conn):
    n = conn.execute(
        text("SELECT count(*) FROM fact_flight WHERE pax_male + pax_female + pax_child > seats")
    ).scalar()
    assert n == 0


def test_all_rows_marked_synthetic(conn):
    assert conn.execute(text("SELECT bool_and(is_synthetic) FROM fact_flight")).scalar()
