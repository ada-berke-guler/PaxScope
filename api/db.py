"""Database engine, connection dependency and table definitions.

The schema is owned by Alembic (db/versions). The tables are described here
only as far as the API reads them, so the app does not need to inspect the
database at startup.
"""

from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    Connection,
    Date,
    Engine,
    Integer,
    MetaData,
    Numeric,
    SmallInteger,
    String,
    Table,
    Text,
    create_engine,
)

from api.settings import get_settings

metadata = MetaData()

fact_flight = Table(
    "fact_flight",
    metadata,
    Column("flight_id", BigInteger, primary_key=True),
    Column("carrier_code", String(3)),
    Column("flight_no", Text),
    Column("dep_airport_key", Integer),
    Column("arr_airport_key", Integer),
    Column("flight_date", Date),
    Column("aircraft_key", Integer),
    Column("seats", SmallInteger),
    Column("pax_male", SmallInteger),
    Column("pax_female", SmallInteger),
    Column("pax_child", SmallInteger),
    Column("pax_infant", SmallInteger),
    Column("pax_total", SmallInteger),
    Column("is_synthetic", Boolean),
)

fact_route_month = Table(
    "fact_route_month",
    metadata,
    Column("route_month_id", BigInteger, primary_key=True),
    Column("dep_airport_key", Integer),
    Column("arr_airport_key", Integer),
)

dim_airport = Table(
    "dim_airport",
    metadata,
    Column("airport_key", Integer, primary_key=True),
    Column("iata_code", String(3)),
    Column("icao_code", String(4)),
    Column("name", Text),
    Column("city", Text),
    Column("country_code", String(2)),
    Column("country_name", Text),
    Column("latitude", Numeric),
    Column("longitude", Numeric),
)

dim_carrier = Table(
    "dim_carrier",
    metadata,
    Column("carrier_key", Integer, primary_key=True),
    Column("carrier_code", String(3)),
    Column("name", Text),
)

dim_aircraft = Table(
    "dim_aircraft",
    metadata,
    Column("aircraft_key", Integer, primary_key=True),
    Column("type_code", String(4)),
    Column("name", Text),
    Column("seats", SmallInteger),
)


@lru_cache
def get_engine() -> Engine:
    return create_engine(
        get_settings().database_url,
        pool_pre_ping=True,  # survive a database restart (free hosting sleeps)
        pool_size=5,
        max_overflow=5,
        # Hosted databases often sit behind PgBouncer, where the next transaction can run on
        # another server connection that does not know a statement prepared earlier.
        connect_args={"prepare_threshold": None},
    )


def get_conn() -> Iterator[Connection]:
    """FastAPI dependency: one connection per request, returned to the pool after."""
    with get_engine().connect() as conn:
        yield conn
