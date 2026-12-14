"""dim_airport from OurAirports (public domain).

Extract: download airports.csv and countries.csv to data/raw/ourairports/<date>/.
Transform: keep airports with a valid IATA code, one row per IATA code.
Load: upsert on iata_code.
"""

import logging
from datetime import date
from pathlib import Path
from typing import Any

import pandas as pd
import requests
from sqlalchemy import Connection

from etl.db import upsert
from etl.settings import RAW_DIR

log = logging.getLogger(__name__)

BASE_URL = "https://davidmegginson.github.io/ourairports-data"
FILES = ("airports.csv", "countries.csv")
KEPT_TYPES = {"large_airport": 0, "medium_airport": 1, "small_airport": 2}


def extract(refresh: bool = False) -> Path:
    """Download the CSV files once per day. Returns the folder they are in."""
    target = RAW_DIR / "ourairports" / date.today().isoformat()
    target.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        path = target / name
        if path.exists() and not refresh:
            log.info("Using cached %s", path.relative_to(RAW_DIR))
            continue
        log.info("Downloading %s", name)
        resp = requests.get(
            f"{BASE_URL}/{name}", timeout=60, headers={"User-Agent": "PaxScope-ETL"}
        )
        resp.raise_for_status()
        path.write_bytes(resp.content)
    return target


def read_csv(path: Path) -> pd.DataFrame:
    # keep_default_na=False: otherwise pandas turns the country code "NA" (Namibia)
    # into a missing value.
    return pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8")


def transform(airports: pd.DataFrame, countries: pd.DataFrame) -> pd.DataFrame:
    df = airports.copy()
    df["iata_code"] = df["iata_code"].str.strip().str.upper()
    df = df[df["iata_code"].str.fullmatch(r"[A-Z]{3}") & df["type"].isin(KEPT_TYPES)]

    # Some IATA codes appear more than once (e.g. an old field next to the new airport).
    # Prefer airports with scheduled service, then the bigger airport type.
    df = df.assign(
        _sched=(df["scheduled_service"] != "yes").astype(int),
        _type=df["type"].map(KEPT_TYPES),
    )
    df = df.sort_values(["iata_code", "_sched", "_type"]).drop_duplicates("iata_code")

    # Newer files have an icao_code column; older ones only gps_code.
    icao = df["icao_code"] if "icao_code" in df.columns else df["gps_code"]
    icao = icao.str.strip().str.upper()
    df["icao_code"] = icao.where(icao.str.fullmatch(r"[A-Z0-9]{4}"), None)

    country_names = countries.set_index("code")["name"]
    out = pd.DataFrame(
        {
            "iata_code": df["iata_code"],
            "icao_code": df["icao_code"],
            "name": df["name"].str.strip(),
            "city": df["municipality"].str.strip().mask(lambda s: s == ""),
            "country_code": df["iso_country"],
            "country_name": df["iso_country"].map(country_names),
            "latitude": pd.to_numeric(df["latitude_deg"], errors="coerce").round(6),
            "longitude": pd.to_numeric(df["longitude_deg"], errors="coerce").round(6),
            "airport_type": df["type"],
        }
    )
    return out.reset_index(drop=True)


def to_records(df: pd.DataFrame) -> list[dict[str, Any]]:
    """DataFrame -> list of dicts, with NaN turned into None (SQL NULL)."""
    return df.astype(object).where(df.notna(), None).to_dict("records")


def load(conn: Connection, refresh: bool = False) -> int:
    folder = extract(refresh)
    df = transform(read_csv(folder / "airports.csv"), read_csv(folder / "countries.csv"))
    return upsert(conn, "dim_airport", to_records(df), ["iata_code"])
