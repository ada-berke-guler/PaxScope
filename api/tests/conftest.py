"""Endpoint tests run against a real PostgreSQL, in a separate "<name>_test" database.

The test data is written in one transaction that is never committed. Nothing has to be
cleaned up, and the development database is never touched.

Without a database server the tests are skipped, except in CI, where that is an error.
"""

import datetime as dt
import os
import subprocess
import sys

import pytest
from dotenv import load_dotenv
from fastapi.testclient import TestClient
from sqlalchemy import Connection, MetaData, create_engine, insert, text
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import OperationalError

from api.tests.data import AIRCRAFT, AIRPORTS, CARRIERS, FIRST_DAY, FLIGHTS, ROUTES
from etl.dimensions import dates
from etl.settings import REPO_ROOT

load_dotenv(REPO_ROOT / ".env")


def create_test_database() -> URL:
    """Create "<name>_test" next to the normal database if needed and migrate it."""
    if not os.getenv("DATABASE_URL"):
        raise RuntimeError("DATABASE_URL is not set")
    url = make_url(os.environ["DATABASE_URL"])
    test_url = url.set(database=f"{url.database}_test")

    admin = create_engine(url, isolation_level="AUTOCOMMIT")
    with admin.connect() as conn:
        found = conn.execute(
            text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": test_url.database}
        ).scalar()
        if not found:
            conn.execute(text(f'CREATE DATABASE "{test_url.database}"'))
    admin.dispose()

    subprocess.run(
        [sys.executable, "-m", "alembic", "-c", "db/alembic.ini", "upgrade", "head"],
        cwd=REPO_ROOT,
        env=os.environ | {"DATABASE_URL": test_url.render_as_string(hide_password=False)},
        check=True,
    )
    return test_url


def insert_test_data(conn: Connection) -> None:
    metadata = MetaData()
    metadata.reflect(conn)
    t = metadata.tables

    dates.load(conn)
    conn.execute(
        insert(t["dim_airport"]),
        [
            dict(
                zip(
                    ("iata_code", "icao_code", "name", "city", "country_code", "country_name"),
                    row,
                    strict=True,
                )
            )
            for row in AIRPORTS
        ],
    )
    conn.execute(
        insert(t["dim_carrier"]), [{"carrier_code": code, "name": name} for code, name in CARRIERS]
    )
    conn.execute(
        insert(t["dim_aircraft"]),
        [{"type_code": code, "name": name, "seats": seats} for code, name, seats in AIRCRAFT],
    )
    conn.execute(
        insert(t["dim_source"]), [{"name": "test", "url": "http://test", "license_note": "none"}]
    )

    airport = dict(conn.execute(text("SELECT iata_code, airport_key FROM dim_airport")).all())
    aircraft = dict(conn.execute(text("SELECT type_code, aircraft_key FROM dim_aircraft")).all())
    source = conn.execute(text("SELECT source_key FROM dim_source")).scalar_one()

    conn.execute(
        insert(t["fact_route_month"]),
        [
            {
                "dep_airport_key": airport[dep],
                "arr_airport_key": airport[arr],
                "month_start": FIRST_DAY,
                "eurostat_route": f"{dep}_{arr}",
                "source_key": source,
            }
            for dep, arr in ROUTES
        ],
    )
    conn.execute(
        insert(t["fact_flight"]),
        [
            {
                "flight_id": x["id"],
                "carrier_code": x["carrier"],
                "flight_no": x["flight_no"],
                "dep_airport_key": airport[x["dep"]],
                "arr_airport_key": airport[x["arr"]],
                "flight_date": dt.date.fromisoformat(x["date"]),
                "aircraft_key": aircraft[x["aircraft"]],
                "seats": x["seats"],
                "pax_male": x["male"],
                "pax_female": x["female"],
                "pax_child": x["child"],
                "pax_infant": x["infant"],
            }
            for x in FLIGHTS
        ],
    )


@pytest.fixture(scope="session")
def test_engine():
    try:
        url = create_test_database()
    except (OperationalError, RuntimeError) as exc:
        if os.getenv("CI"):
            raise
        pytest.skip(f"no database: {exc}")
    engine = create_engine(url)
    yield engine
    engine.dispose()


@pytest.fixture(scope="session")
def db(test_engine):
    """Connection that sees the test data."""
    with test_engine.connect() as conn:
        insert_test_data(conn)
        yield conn
        conn.rollback()


@pytest.fixture(scope="session")
def client(db):
    # Imported here because api.main needs DATABASE_URL at import time.
    from api.db import get_conn
    from api.main import app

    def test_conn():
        # Savepoint: a failing query must not break the transaction for later tests.
        with db.begin_nested():
            yield db

    app.dependency_overrides[get_conn] = test_conn
    # Server errors become 500 responses, as they would for a real client.
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c
    app.dependency_overrides.clear()
