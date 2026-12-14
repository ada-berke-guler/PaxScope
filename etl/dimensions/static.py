"""dim_aircraft, dim_carrier, dim_source: loaded from YAML files in config/."""

import re
from typing import Any

from sqlalchemy import Connection

from etl.db import upsert
from etl.settings import load_config

# Two letters + one digit: never a real IATA (2 chars) or ICAO (3 letters) airline code.
FICTIONAL_CARRIER_CODE = re.compile(r"^[A-Z]{2}[0-9]$")


def aircraft_rows() -> list[dict[str, Any]]:
    return [
        {"type_code": str(a["type_code"]), "name": a["name"], "seats": int(a["seats"])}
        for a in load_config("aircraft")["aircraft"]
    ]


def carrier_rows() -> list[dict[str, Any]]:
    rows = []
    for c in load_config("carriers")["carriers"]:
        if not FICTIONAL_CARRIER_CODE.match(c["code"]):
            raise ValueError(f"Carrier code {c['code']!r} is not in the fictional AA9 format")
        rows.append({"carrier_code": c["code"], "name": c["name"], "is_fictional": True})
    return rows


def source_rows() -> list[dict[str, Any]]:
    return [
        {"name": s["name"], "url": s["url"], "license_note": s["license_note"]}
        for s in load_config("sources")["sources"]
    ]


def load_aircraft(conn: Connection, refresh: bool = False) -> int:
    return upsert(conn, "dim_aircraft", aircraft_rows(), ["type_code"])


def load_carriers(conn: Connection, refresh: bool = False) -> int:
    return upsert(conn, "dim_carrier", carrier_rows(), ["carrier_code"])


def load_sources(conn: Connection, refresh: bool = False) -> int:
    return upsert(conn, "dim_source", source_rows(), ["name"])
