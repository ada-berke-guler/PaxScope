from datetime import date

import pytest

from etl.dimensions.dates import build_rows, date_row, easter_sunday, iata_season, last_sunday


@pytest.mark.parametrize(
    ("year", "expected"),
    [
        (2023, date(2023, 4, 9)),
        (2024, date(2024, 3, 31)),
        (2025, date(2025, 4, 20)),
        (2026, date(2026, 4, 5)),
    ],
)
def test_easter_sunday(year, expected):
    assert easter_sunday(year) == expected


def test_last_sunday():
    assert last_sunday(2026, 3) == date(2026, 3, 29)
    assert last_sunday(2026, 10) == date(2026, 10, 25)
    assert last_sunday(2024, 3) == date(2024, 3, 31)  # the last day itself is a Sunday


def test_iata_season_boundaries():
    assert iata_season(date(2026, 3, 28)) == "winter"
    assert iata_season(date(2026, 3, 29)) == "summer"
    assert iata_season(date(2026, 10, 24)) == "summer"
    assert iata_season(date(2026, 10, 25)) == "winter"


def test_date_row_fields():
    row = date_row(date(2026, 2, 16))
    assert row["date_key"] == 20260216
    assert row["quarter"] == 1
    assert row["weekday"] == 1  # Monday
    assert row["weekday_name"] == "Monday"
    assert row["is_weekend"] is False
    assert row["season"] == "winter"


def test_summer_is_school_holiday():
    assert date_row(date(2026, 7, 15))["is_school_holiday"] is True
    assert date_row(date(2026, 6, 10))["is_school_holiday"] is False


def test_build_rows_has_unique_consecutive_days():
    rows = build_rows(date(2024, 1, 1), date(2024, 12, 31))
    assert len(rows) == 366  # leap year
    assert len({r["date_key"] for r in rows}) == 366
