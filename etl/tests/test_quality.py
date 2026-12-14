from datetime import date

import pandas as pd

from etl.quality import check_routes

KNOWN = {"EDDL", "LTAI"}


def _df(rows: list[dict]) -> pd.DataFrame:
    base = {
        "eurostat_route": "DE_EDDL_TR_LTAI",
        "dep_icao": "EDDL",
        "arr_icao": "LTAI",
        "passengers_carried": 150,
        "passengers_on_board": 150,
        "seats": 189,
        "flights": 1,
    }
    df = pd.DataFrame([{**base, **r} for r in rows])
    for col in ["passengers_carried", "passengers_on_board", "seats", "flights"]:
        df[col] = df[col].astype("Int64")
    return df


def _checks(issues, severity=None):
    return [i.check for i in issues if severity is None or i.severity == severity]


def test_clean_data_has_no_issues():
    df = _df([{"month_start": date(2024, 1, 1)}, {"month_start": date(2024, 2, 1)}])
    clean, issues = check_routes(df, KNOWN)
    assert len(clean) == 2
    assert issues == []


def test_unknown_airport_is_dropped():
    df = _df([{"month_start": date(2024, 1, 1), "dep_icao": "ZZZZ"}])
    clean, issues = check_routes(df, KNOWN)
    assert clean.empty
    assert _checks(issues, "error") == ["unknown_airport"]


def test_negative_value_is_dropped():
    df = _df([{"month_start": date(2024, 1, 1), "seats": -5}])
    clean, issues = check_routes(df, KNOWN)
    assert clean.empty
    assert "negative_value" in _checks(issues, "error")


def test_passengers_over_seats_is_warning_and_kept():
    df = _df([{"month_start": date(2024, 1, 1), "passengers_on_board": 250}])
    clean, issues = check_routes(df, KNOWN)
    assert len(clean) == 1
    assert "passengers_over_seats" in _checks(issues, "warning")


def test_missing_month_is_reported():
    df = _df([{"month_start": date(2024, 1, 1)}, {"month_start": date(2024, 3, 1)}])
    _, issues = check_routes(df, KNOWN)
    gaps = [i for i in issues if i.check == "missing_month"]
    assert [g.month for g in gaps] == ["2024-02"]


def test_missing_seats_is_warning():
    df = _df([{"month_start": date(2024, 1, 1), "seats": None}])
    clean, issues = check_routes(df, KNOWN)
    assert len(clean) == 1
    assert "missing_measure" in _checks(issues, "warning")
