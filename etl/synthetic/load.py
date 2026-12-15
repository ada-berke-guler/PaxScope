"""Database side of the generator: read monthly totals, write fact_flight, verify."""

import io
import logging
import os
from dataclasses import dataclass

import pandas as pd
from sqlalchemy import Connection, text

from etl.settings import load_config
from etl.synthetic.generator import (
    Aircraft,
    CalibrationError,
    Carrier,
    MixConfig,
    build_route_months,
    calibration_errors,
    generate,
)

log = logging.getLogger(__name__)

COPY_COLUMNS = [
    "route_month_id",
    "carrier_code",
    "flight_no",
    "dep_airport_key",
    "arr_airport_key",
    "flight_date",
    "aircraft_key",
    "seats",
    "pax_male",
    "pax_female",
    "pax_child",
    "pax_infant",
    "is_synthetic",
]

ROUTE_MONTHS_SQL = """
SELECT rm.route_month_id, d.iata_code AS dep_iata, a.iata_code AS arr_iata,
       d.country_code AS dep_country, a.country_code AS arr_country,
       rm.dep_airport_key, rm.arr_airport_key, rm.month_start,
       rm.passengers_on_board, rm.seats, rm.flights
FROM fact_route_month rm
JOIN dim_airport d ON d.airport_key = rm.dep_airport_key
JOIN dim_airport a ON a.airport_key = rm.arr_airport_key
ORDER BY rm.route_month_id
"""

# E8: every route-month must match Eurostat exactly. Returns the ones that do not.
CALIBRATION_SQL = """
SELECT rm.route_month_id, rm.passengers_on_board AS expected_pax,
       COALESCE(SUM(f.pax_total), 0) AS actual_pax,
       rm.flights AS expected_flights, COUNT(f.flight_id) AS actual_flights
FROM fact_route_month rm
LEFT JOIN fact_flight f ON f.route_month_id = rm.route_month_id
WHERE rm.passengers_on_board IS NOT NULL AND rm.flights > 0
GROUP BY rm.route_month_id
HAVING COALESCE(SUM(f.pax_total), 0) <> rm.passengers_on_board
    OR COUNT(f.flight_id) <> rm.flights
"""


@dataclass
class GenerateResult:
    route_months: int
    skipped: int
    flights: int
    passengers: int


def load_inputs(seed: int | None = None) -> tuple[list[Aircraft], list[Carrier], MixConfig]:
    aircraft = [
        Aircraft(str(a["type_code"]), int(a["seats"])) for a in load_config("aircraft")["aircraft"]
    ]
    carriers = [Carrier(c["code"], float(c["share"])) for c in load_config("carriers")["carriers"]]
    env_seed = os.getenv("SYNTH_SEED")
    cfg = MixConfig.from_dict(
        load_config("pax_mix"), seed if seed is not None else (int(env_seed) if env_seed else None)
    )
    return aircraft, carriers, cfg


def partner_iata(conn: Connection) -> set[str]:
    icao = load_config("scope")["eurostat"]["partner_airports"]
    rows = conn.execute(
        text("SELECT iata_code FROM dim_airport WHERE icao_code = ANY(:icao)"), {"icao": icao}
    )
    return {r[0] for r in rows}


def copy_flights(conn: Connection, df: pd.DataFrame) -> None:
    """COPY is PostgreSQL's bulk loader: one stream instead of 150,000 INSERTs."""
    buf = io.StringIO()
    df[COPY_COLUMNS].to_csv(buf, index=False, header=False)
    buf.seek(0)
    raw = conn.connection.driver_connection  # the psycopg connection in this transaction
    with raw.cursor() as cur:
        with cur.copy(
            f"COPY fact_flight ({', '.join(COPY_COLUMNS)}) FROM STDIN WITH (FORMAT csv)"
        ) as cp:
            while chunk := buf.read(1 << 20):
                cp.write(chunk)


FOREIGN_KEYS_SQL = """
SELECT conname, pg_get_constraintdef(oid)
FROM pg_constraint
WHERE conrelid = 'fact_flight'::regclass AND contype = 'f'
ORDER BY conname
"""


def copy_with_deferred_fk_check(conn: Connection, df: pd.DataFrame) -> None:
    """Bulk load pattern from the PostgreSQL docs ("Populating a Database"):
    drop the foreign keys, COPY, add them back.

    With the keys in place PostgreSQL checks each of the 150,000 rows one by one
    (~75 s here). Adding a key back checks all rows in one set-based query (~1 s).
    Everything runs in one transaction, so if a key fails to validate, the whole
    load is rolled back and the old data and constraints are kept.
    """
    fks = conn.execute(text(FOREIGN_KEYS_SQL)).all()
    for name, _ in fks:
        conn.execute(text(f'ALTER TABLE fact_flight DROP CONSTRAINT "{name}"'))
    copy_flights(conn, df)
    for name, definition in fks:
        conn.execute(text(f'ALTER TABLE fact_flight ADD CONSTRAINT "{name}" {definition}'))


def check_calibration(conn: Connection) -> pd.DataFrame:
    return pd.DataFrame(conn.execute(text(CALIBRATION_SQL)).mappings().all())


def run(conn: Connection, seed: int | None = None) -> GenerateResult:
    aircraft, carriers, cfg = load_inputs(seed)
    partners = partner_iata(conn)
    if not partners:
        raise RuntimeError("Partner airports not found in dim_airport. Run load-dims first.")

    source = pd.DataFrame(conn.execute(text(ROUTE_MONTHS_SQL)).mappings().all())
    if source.empty:
        raise RuntimeError("fact_route_month is empty. Run load-eurostat first.")
    route_months, skipped = build_route_months(source, partners)

    log.info("Generating flights for %d route-months (seed %d)", len(route_months), cfg.seed)
    flights = generate(route_months, aircraft, carriers, cfg)

    bad = calibration_errors(flights, route_months)
    if not bad.empty:
        raise CalibrationError(f"{len(bad)} route-months do not match Eurostat:\n{bad.head()}")

    aircraft_keys = dict(
        conn.execute(text("SELECT type_code, aircraft_key FROM dim_aircraft")).all()
    )
    missing = set(flights["aircraft_type"]) - aircraft_keys.keys()
    if missing:
        raise RuntimeError(f"Aircraft types not in dim_aircraft: {missing}. Run load-dims.")
    flights["aircraft_key"] = flights["aircraft_type"].map(aircraft_keys)
    flights["is_synthetic"] = True

    # Synthetic data is fully derived, so it is replaced as a whole (same transaction:
    # if anything below fails, the old flights are still there).
    conn.execute(text("DELETE FROM fact_flight WHERE is_synthetic"))
    # Restart the id counter so the same seed also gives the same flight ids
    # (links like /flights/123 keep working after a reload).
    if not conn.execute(text("SELECT EXISTS (SELECT 1 FROM fact_flight)")).scalar():
        conn.execute(text("ALTER TABLE fact_flight ALTER COLUMN flight_id RESTART WITH 1"))
    copy_with_deferred_fk_check(conn, flights)

    # Fresh statistics for the query planner after replacing the whole table.
    conn.execute(text("ANALYZE fact_flight"))

    # Same check again, now in SQL on what is really stored.
    bad_db = check_calibration(conn)
    if not bad_db.empty:
        raise CalibrationError(f"{len(bad_db)} route-months do not match in the database")

    pax_cols = ["pax_male", "pax_female", "pax_child", "pax_infant"]
    return GenerateResult(
        route_months=len(route_months),
        skipped=skipped,
        flights=len(flights),
        passengers=int(flights[pax_cols].to_numpy().sum()),
    )
