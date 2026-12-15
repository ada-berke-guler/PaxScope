"""Query parameters of the flight endpoints and their translation to SQL.

/flights and /flights/summary share FlightFilters, so the table and the summary
cards can never disagree about which flights are selected.
"""

import datetime as dt
from typing import Annotated, Literal, Self

from pydantic import BaseModel, Field, StringConstraints, model_validator
from sqlalchemy import (
    ARRAY,
    ColumnElement,
    Connection,
    Integer,
    Select,
    cast,
    false,
    func,
    select,
)

from api.db import dim_aircraft, dim_airport
from api.queries import LOAD_FACTOR, f, served_airport_keys

MAX_WINDOW_DAYS = 7
DEFAULT_PAGE_SIZE = 50
MAX_PAGE_SIZE = 200
# Upper bounds keep absurd numbers from overflowing the database integer types.
MAX_PAX = 1000
MAX_PAGE = 1_000_000

AirportCode = Annotated[str, StringConstraints(pattern=r"^[A-Za-z]{3}$", to_upper=True)]
CarrierCode = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9]{2,3}$", to_upper=True)]
AircraftCode = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9]{3,4}$", to_upper=True)]
FlightNo = Annotated[str, StringConstraints(pattern=r"^[0-9]{1,4}$")]


def date_window(day: dt.date, days: int) -> tuple[dt.date, dt.date]:
    """day ± days, both ends included, clamped to the range Python dates support."""
    first = max(day.toordinal() - days, dt.date.min.toordinal())
    last = min(day.toordinal() + days, dt.date.max.toordinal())
    return dt.date.fromordinal(first), dt.date.fromordinal(last)


class FlightFilters(BaseModel):
    date: dt.date | None = Field(None, description="Flight date (YYYY-MM-DD)")
    window_days: int = Field(
        0, ge=0, le=MAX_WINDOW_DAYS, description="Also include ±N days. Requires `date`."
    )
    carrier: CarrierCode | None = Field(None, description="Carrier code, e.g. AR7")
    flight_no: FlightNo | None = Field(None, description="Flight number without carrier code")
    dep: AirportCode | None = Field(None, description="Departure airport (IATA)")
    arr: AirportCode | None = Field(None, description="Arrival airport (IATA)")
    aircraft: AircraftCode | None = Field(None, description="Aircraft type code, e.g. 738")
    min_total: int | None = Field(None, ge=0, le=MAX_PAX, description="Minimum total passengers")
    max_total: int | None = Field(None, ge=0, le=MAX_PAX, description="Maximum total passengers")
    min_lf: float | None = Field(None, ge=0, le=1, description="Minimum load factor, 0 to 1")
    max_lf: float | None = Field(None, ge=0, le=1, description="Maximum load factor, 0 to 1")

    @model_validator(mode="after")
    def check_combinations(self) -> Self:
        if self.window_days and self.date is None:
            raise ValueError("window_days requires date")
        for name in ("total", "lf"):
            low, high = getattr(self, f"min_{name}"), getattr(self, f"max_{name}")
            if low is not None and high is not None and low > high:
                raise ValueError(f"min_{name} must not be greater than max_{name}")
        return self

    def conditions(self, conn: Connection) -> list[ColumnElement[bool]]:
        """WHERE conditions that only use fact_flight columns, so no joins are needed.

        Airport and aircraft codes are looked up first. A well-formed code that is
        not in the database matches no flights.
        """
        where: list[ColumnElement[bool]] = []
        if self.date is not None:
            where.append(f.c.flight_date.between(*date_window(self.date, self.window_days)))
        if self.carrier is not None:
            where.append(f.c.carrier_code == self.carrier)
        if self.flight_no is not None:
            where.append(f.c.flight_no == self.flight_no)

        a, ac = dim_airport.c, dim_aircraft.c
        for code, code_col, key_col, fact_col in (
            (self.dep, a.iata_code, a.airport_key, f.c.dep_airport_key),
            (self.arr, a.iata_code, a.airport_key, f.c.arr_airport_key),
            (self.aircraft, ac.type_code, ac.aircraft_key, f.c.aircraft_key),
        ):
            if code is not None:
                key = conn.execute(select(key_col).where(code_col == code)).scalar()
                where.append(false() if key is None else fact_col == key)

        if self.min_total is not None:
            where.append(f.c.pax_total >= self.min_total)
        if self.max_total is not None:
            where.append(f.c.pax_total <= self.max_total)
        if self.min_lf is not None:
            where.append(LOAD_FACTOR.element >= self.min_lf)
        if self.max_lf is not None:
            where.append(LOAD_FACTOR.element <= self.max_lf)
        return where


SortField = Literal[
    "carrier",
    "flight_no",
    "dep",
    "arr",
    "date",
    "aircraft",
    "seats",
    "male",
    "female",
    "child",
    "infant",
    "total",
    "load_factor",
]

# Whitelist: the request only ever picks a key of this dict, its text never reaches SQL.
# The two groups of three columns are unique per flight and each matches an index.
SORT_COLUMNS: dict[str, tuple[ColumnElement, ...]] = {
    "date": (f.c.flight_date, f.c.carrier_code, f.c.flight_no),
    "carrier": (f.c.carrier_code, f.c.flight_no, f.c.flight_date),
    "flight_no": (f.c.flight_no,),
    "seats": (f.c.seats,),
    "male": (f.c.pax_male,),
    "female": (f.c.pax_female,),
    "child": (f.c.pax_child,),
    "infant": (f.c.pax_infant,),
    "total": (f.c.pax_total,),
    "load_factor": (LOAD_FACTOR.element,),
}

# The flight table only has keys for these, but they must sort by code. The keys are
# fetched in code order (a few dozen at most) and flights sort by position in that list.
# Joining the dimension table instead made PostgreSQL pick a plan that took 6 seconds.
KEYS_IN_CODE_ORDER: dict[str, tuple[ColumnElement, Select]] = {
    "dep": (
        f.c.dep_airport_key,
        select(dim_airport.c.airport_key)
        .where(dim_airport.c.airport_key.in_(served_airport_keys()))
        .order_by(dim_airport.c.iata_code),
    ),
    "aircraft": (
        f.c.aircraft_key,
        select(dim_aircraft.c.aircraft_key).order_by(dim_aircraft.c.type_code),
    ),
}
KEYS_IN_CODE_ORDER["arr"] = (f.c.arr_airport_key, KEYS_IN_CODE_ORDER["dep"][1])


class FlightExportParams(FlightFilters):
    """Filters and sorting without paging: the CSV export returns every match."""

    sort: SortField = Field("date", description="Column to sort by")
    order: Literal["asc", "desc"] = "asc"

    def order_by(self, conn: Connection) -> list[ColumnElement]:
        """ORDER BY with a fixed order for equal values, so that no flight is
        repeated or skipped between pages."""
        if self.sort in KEYS_IN_CODE_ORDER:
            column, stmt = KEYS_IN_CODE_ORDER[self.sort]
            keys = list(conn.execute(stmt).scalars())
            columns = (func.array_position(cast(keys, ARRAY(Integer)), column),)
        else:
            columns = SORT_COLUMNS[self.sort]
        directed = [c.desc() if self.order == "desc" else c.asc() for c in columns]
        if len(columns) == 1:
            directed += [f.c.flight_date, f.c.flight_id]
        return directed


class FlightListParams(FlightExportParams):
    page: int = Field(1, ge=1, le=MAX_PAGE)
    page_size: int = Field(DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE)
