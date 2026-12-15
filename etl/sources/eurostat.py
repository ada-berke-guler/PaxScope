"""Eurostat avia_par_<country>: monthly passengers, seats and flights per airport pair.

Extract: SDMX-CSV from the Eurostat API to data/raw/eurostat/<date>/ (E1).
Transform: long format -> one row per directed route and month.
         DE_EDDL_TR_LTAI + *_DEP measures -> DUS -> AYT
         DE_EDDL_TR_LTAI + *_ARR measures -> AYT -> DUS
Check: etl.quality.check_routes.
Load: upsert into fact_route_month.
"""

import logging
import time
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import pandas as pd
import requests
from sqlalchemy import Connection, text

from etl.db import to_records, upsert
from etl.quality import MEASURES, Issue, check_routes
from etl.settings import RAW_DIR

log = logging.getLogger(__name__)

API_URL = "https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data"
HEADERS = {"User-Agent": "PaxScope-ETL"}
GZIP_MAGIC = b"\x1f\x8b"
MAX_ATTEMPTS = 5
RETRY_WAIT_SECONDS = 10

# Eurostat measure code -> our column. Each comes as _DEP and _ARR.
MEASURE_CODES = {
    "PAS_CRD": "passengers_carried",
    "PAS_BRD": "passengers_on_board",
    "ST_PAS": "seats",
    "CAF_PAS": "flights",
}

ROUTE_PATTERN = (
    r"^(?P<rep_country>[A-Z]{2})_(?P<rep_icao>[A-Z0-9]{4})"
    r"_(?P<partner_country>[A-Z]{2})_(?P<partner_icao>[A-Z0-9]{4})$"
)


class ExtractError(RuntimeError):
    pass


@dataclass
class EurostatResult:
    rows_extracted: int = 0
    rows_loaded: int = 0
    issues: list[Issue] = field(default_factory=list)
    routes: pd.DataFrame | None = None  # clean rows, used for the coverage report


# ---------- extract ----------


def extract(country: str, start: str, end: str, refresh: bool = False) -> Path:
    path = (
        RAW_DIR / "eurostat" / date.today().isoformat() / f"avia_par_{country}_{start}_{end}.csv.gz"
    )
    if path.exists() and not refresh:
        log.info("Using cached %s", path.name)
        return path
    path.parent.mkdir(parents=True, exist_ok=True)

    measures = "+".join(f"{m}_{d}" for m in MEASURE_CODES for d in ("DEP", "ARR"))
    url = f"{API_URL}/avia_par_{country}/M..{measures}."
    params = {"format": "SDMX-CSV", "startPeriod": start, "endPeriod": end, "compressed": "true"}

    for attempt in range(1, MAX_ATTEMPTS + 1):
        log.info("Downloading avia_par_%s (attempt %d)", country, attempt)
        try:
            resp = requests.get(url, params=params, headers=HEADERS, timeout=180)
            # Large queries are prepared asynchronously: the first answer can be a
            # short "not ready yet" message instead of the gzip file.
            if resp.status_code == 200 and resp.content[:2] == GZIP_MAGIC:
                path.write_bytes(resp.content)
                return path
            reason = f"HTTP {resp.status_code}, {len(resp.content)} bytes, not gzip"
        except requests.RequestException as exc:
            reason = str(exc)
        log.warning("avia_par_%s not ready: %s", country, reason)
        if attempt < MAX_ATTEMPTS:
            time.sleep(RETRY_WAIT_SECONDS * attempt)

    raise ExtractError(f"avia_par_{country}: no data after {MAX_ATTEMPTS} attempts ({reason})")


# ---------- transform ----------


def read_raw(path_or_buffer) -> pd.DataFrame:
    return pd.read_csv(
        path_or_buffer,
        compression="infer",
        dtype=str,
        keep_default_na=False,
        usecols=["tra_meas", "airp_pr", "TIME_PERIOD", "OBS_VALUE"],
    )


def transform(raw: pd.DataFrame, partner_icao: set[str], start: str, end: str) -> pd.DataFrame:
    """Long Eurostat rows -> one row per (directed route, month) with 4 measures."""
    parts = raw["airp_pr"].str.extract(ROUTE_PATTERN)
    df = pd.concat([raw, parts], axis=1).dropna(subset=["partner_icao"])
    df = df[df["partner_icao"].isin(partner_icao)]
    df = df[(df["TIME_PERIOD"] >= start) & (df["TIME_PERIOD"] <= end)]

    meas = df["tra_meas"].str.extract(r"^(?P<code>.+)_(?P<direction>DEP|ARR)$")
    df = pd.concat([df, meas], axis=1)
    df = df[df["code"].isin(MEASURE_CODES)]

    is_dep = df["direction"] == "DEP"
    df = df.assign(
        measure=df["code"].map(MEASURE_CODES),
        value=pd.to_numeric(df["OBS_VALUE"], errors="coerce"),  # "" or ":" -> NaN
        dep_icao=df["rep_icao"].where(is_dep, df["partner_icao"]),
        arr_icao=df["partner_icao"].where(is_dep, df["rep_icao"]),
        month_start=pd.to_datetime(df["TIME_PERIOD"] + "-01").dt.date,
    )

    index = ["airp_pr", "dep_icao", "arr_icao", "month_start"]
    # pivot (not pivot_table) raises if a route/month/measure appears twice.
    wide = df.pivot(index=index, columns="measure", values="value")
    wide = (
        wide.reindex(columns=MEASURES).reset_index().rename(columns={"airp_pr": "eurostat_route"})
    )
    wide.columns.name = None
    for col in MEASURES:
        wide[col] = wide[col].round().astype("Int64")
    return wide.sort_values(["dep_icao", "arr_icao", "month_start"]).reset_index(drop=True)


# ---------- load ----------


def airport_keys(conn: Connection) -> dict[str, int]:
    rows = conn.execute(
        text("SELECT icao_code, airport_key FROM dim_airport WHERE icao_code IS NOT NULL")
    )
    return dict(rows.all())


def source_key(conn: Connection) -> int:
    key = conn.execute(text("SELECT source_key FROM dim_source WHERE name = 'Eurostat'")).scalar()
    if key is None:
        raise RuntimeError("dim_source has no 'Eurostat' row. Run: python -m etl load-dims")
    return key


def run(
    conn: Connection,
    countries: list[str],
    partner_icao: set[str],
    start: str,
    end: str,
    refresh: bool = False,
) -> EurostatResult:
    result = EurostatResult()
    frames = []
    for country in countries:
        raw = read_raw(extract(country, start, end, refresh))
        result.rows_extracted += len(raw)
        frames.append(transform(raw, partner_icao, start, end))
    routes = pd.concat(frames, ignore_index=True)

    keys = airport_keys(conn)
    clean, issues = check_routes(routes, set(keys))
    result.issues = issues
    result.routes = clean

    if clean.empty:
        raise RuntimeError("No Eurostat rows passed the quality checks")

    out = clean.assign(
        dep_airport_key=clean["dep_icao"].map(keys),
        arr_airport_key=clean["arr_icao"].map(keys),
        source_key=source_key(conn),
    ).drop(columns=["dep_icao", "arr_icao"])
    result.rows_loaded = upsert(
        conn,
        "fact_route_month",
        to_records(out),
        ["dep_airport_key", "arr_airport_key", "month_start"],
    )
    return result
