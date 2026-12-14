"""Data quality checks for monthly route data (E4).

Errors: the row is wrong and is dropped (e.g. negative value, unknown airport).
Warnings: the row is kept but something looks off (e.g. a missing month).
"""

from dataclasses import dataclass
from typing import Literal

import pandas as pd

MEASURES = ["passengers_carried", "passengers_on_board", "seats", "flights"]

# Plausible average seats per flight for scheduled passenger jets on these routes.
SEATS_PER_FLIGHT_RANGE = (70, 450)


@dataclass(frozen=True)
class Issue:
    severity: Literal["error", "warning"]
    check: str
    route: str
    month: str | None
    detail: str


def _month(value) -> str:
    return pd.Timestamp(value).strftime("%Y-%m")


def check_routes(
    df: pd.DataFrame, known_icao: set[str]
) -> tuple[pd.DataFrame, list[Issue]]:
    """df: one row per directed route and month (output of eurostat.transform).
    Returns (rows that passed, issues)."""
    issues: list[Issue] = []
    drop = pd.Series(False, index=df.index)

    def add(mask: pd.Series, severity: str, check: str, detail: str) -> None:
        for _, r in df[mask].iterrows():
            route = f"{r['dep_icao']}->{r['arr_icao']}"
            issues.append(Issue(severity, check, route, _month(r["month_start"]), detail))

    # 1. Airport codes must exist in dim_airport (ICAO -> IATA match).
    unknown = ~df["dep_icao"].isin(known_icao) | ~df["arr_icao"].isin(known_icao)
    add(unknown, "error", "unknown_airport", "ICAO code not found in dim_airport")
    drop |= unknown

    # 2. No negative values.
    negative = (df[MEASURES] < 0).any(axis=1)
    add(negative, "error", "negative_value", "a measure is negative")
    drop |= negative

    # 3. Passengers without any flight is impossible.
    no_flights = (df["flights"].fillna(0) == 0) & (df["passengers_on_board"].fillna(0) > 0)
    add(no_flights, "error", "passengers_without_flights", "passengers > 0 but flights = 0")
    drop |= no_flights

    # 4. Passengers on board cannot exceed seats (infants have no seat, so allow a margin).
    over = df["passengers_on_board"] > df["seats"] * 1.02
    add(over, "warning", "passengers_over_seats", "passengers on board > seats")

    # 5. Missing measures.
    missing = df[["passengers_on_board", "seats", "flights"]].isna().any(axis=1)
    add(missing, "warning", "missing_measure", "passengers, seats or flights missing")

    # 6. Average seats per flight should look like a real aircraft.
    spf = df["seats"] / df["flights"]
    lo, hi = SEATS_PER_FLIGHT_RANGE
    odd = spf.notna() & ((spf < lo) | (spf > hi))
    add(odd, "warning", "seats_per_flight", f"average seats per flight outside {lo}-{hi}")

    clean = df[~drop]

    # 7. Missing months between a route's first and last month.
    for (dep, arr), g in clean.groupby(["dep_icao", "arr_icao"]):
        months = pd.DatetimeIndex(g["month_start"])
        expected = pd.date_range(months.min(), months.max(), freq="MS")
        for m in expected.difference(months):
            issues.append(
                Issue("warning", "missing_month", f"{dep}->{arr}", _month(m), "no data for month")
            )

    return clean.reset_index(drop=True), issues
