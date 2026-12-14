"""dim_date: one row per day, generated in code (no external source)."""

import calendar
from datetime import date, timedelta
from typing import Any

from sqlalchemy import Connection

from etl.db import upsert

DEFAULT_START = date(2022, 1, 1)
DEFAULT_END = date(2027, 12, 31)


def last_sunday(year: int, month: int) -> date:
    last_day = date(year, month, calendar.monthrange(year, month)[1])
    # weekday(): Monday = 0 ... Sunday = 6
    return last_day - timedelta(days=(last_day.weekday() + 1) % 7)


def iata_season(d: date) -> str:
    """IATA summer season runs from the last Sunday of March to the day before
    the last Sunday of October. The rest of the year is winter."""
    summer_start = last_sunday(d.year, 3)
    winter_start = last_sunday(d.year, 10)
    return "summer" if summer_start <= d < winter_start else "winter"


def easter_sunday(year: int) -> date:
    """Western Easter, anonymous Gregorian algorithm (Meeus/Jones/Butcher)."""
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    ell = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * ell) // 451
    month, day = divmod(h + ell - 7 * m + 114, 31)
    return date(year, month, day + 1)


def school_holiday_periods(year: int) -> list[tuple[date, date]]:
    """Approximate school holidays of the main source markets (DE, NL, BE).

    Real dates differ by country and region. This is a simplified union that is
    only used to raise the child/infant share in the synthetic data.
    """
    easter = easter_sunday(year)
    carnival_sunday = easter - timedelta(days=49)
    return [
        (date(year, 1, 1), date(year, 1, 6)),  # Christmas (end)
        (carnival_sunday - timedelta(days=2), carnival_sunday + timedelta(days=7)),  # spring break
        (easter - timedelta(days=7), easter + timedelta(days=7)),  # Easter
        (date(year, 7, 1), date(year, 8, 31)),  # summer
        (date(year, 10, 20), date(year, 11, 2)),  # autumn
        (date(year, 12, 21), date(year, 12, 31)),  # Christmas (start)
    ]


def is_school_holiday(d: date) -> bool:
    return any(start <= d <= end for start, end in school_holiday_periods(d.year))


def date_row(d: date) -> dict[str, Any]:
    iso_year, iso_week, iso_weekday = d.isocalendar()
    return {
        "date_key": d.year * 10000 + d.month * 100 + d.day,
        "date": d,
        "year": d.year,
        "quarter": (d.month - 1) // 3 + 1,
        "month": d.month,
        "month_name": calendar.month_name[d.month],
        "day": d.day,
        "iso_week": iso_week,
        "weekday": iso_weekday,
        "weekday_name": calendar.day_name[d.weekday()],
        "is_weekend": iso_weekday >= 6,
        "season": iata_season(d),
        "is_school_holiday": is_school_holiday(d),
    }


def build_rows(start: date = DEFAULT_START, end: date = DEFAULT_END) -> list[dict[str, Any]]:
    days = (end - start).days + 1
    return [date_row(start + timedelta(days=i)) for i in range(days)]


def load(conn: Connection, refresh: bool = False) -> int:
    return upsert(conn, "dim_date", build_rows(), ["date_key"])
