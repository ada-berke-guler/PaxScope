import io
from datetime import date

import pandas as pd
import pytest

from etl.sources.eurostat import read_raw, transform

HEADER = (
    "DATAFLOW,LAST UPDATE,freq,unit,tra_meas,airp_pr,TIME_PERIOD,OBS_VALUE,OBS_FLAG,CONF_STATUS\n"
)


def _csv(rows: list[tuple[str, str, str, str]]) -> pd.DataFrame:
    body = "".join(f"X,X,M,U,{m},{r},{t},{v},,\n" for m, r, t, v in rows)
    return read_raw(io.StringIO(HEADER + body))


def _route_rows(route: str, month: str, direction: str, pax, brd, seats, flights):
    return [
        (f"PAS_CRD_{direction}", route, month, pax),
        (f"PAS_BRD_{direction}", route, month, brd),
        (f"ST_PAS_{direction}", route, month, seats),
        (f"CAF_PAS_{direction}", route, month, flights),
    ]


def test_dep_and_arr_become_two_directed_routes():
    raw = _csv(
        _route_rows("DE_EDDL_TR_LTAI", "2024-07", "DEP", 100, 101, 189, 1)
        + _route_rows("DE_EDDL_TR_LTAI", "2024-07", "ARR", 90, 91, 189, 1)
    )
    out = transform(raw, {"LTAI"}, "2024-01", "2024-12").set_index(["dep_icao", "arr_icao"])

    dus_ayt = out.loc[("EDDL", "LTAI")]
    assert dus_ayt["passengers_carried"] == 100
    assert dus_ayt["passengers_on_board"] == 101
    assert dus_ayt["seats"] == 189
    assert dus_ayt["flights"] == 1
    assert dus_ayt["month_start"] == date(2024, 7, 1)

    assert out.loc[("LTAI", "EDDL")]["passengers_carried"] == 90


def test_filters_partner_airport_and_period():
    raw = _csv(
        _route_rows("DE_EDDL_TR_LTAI", "2024-07", "DEP", 1, 1, 1, 1)
        + _route_rows("DE_EDDL_ES_LEPA", "2024-07", "DEP", 1, 1, 1, 1)  # Palma: not in scope
        + _route_rows("DE_EDDL_TR_LTAI", "2021-07", "DEP", 1, 1, 1, 1)  # before period
    )
    out = transform(raw, {"LTAI"}, "2022-01", "2024-12")
    assert len(out) == 1
    assert out.iloc[0]["eurostat_route"] == "DE_EDDL_TR_LTAI"


def test_missing_value_becomes_na_not_zero():
    raw = _csv(_route_rows("DE_EDDL_TR_LTAI", "2024-07", "DEP", 100, 100, ":", 1))
    out = transform(raw, {"LTAI"}, "2024-01", "2024-12")
    assert pd.isna(out.iloc[0]["seats"])


def test_duplicate_observation_is_rejected():
    rows = _route_rows("DE_EDDL_TR_LTAI", "2024-07", "DEP", 1, 1, 1, 1)
    with pytest.raises(ValueError):
        transform(_csv(rows + rows[:1]), {"LTAI"}, "2024-01", "2024-12")


def test_aggregate_codes_are_ignored():
    raw = _csv(
        _route_rows("DE_EDDL_TR_LTAI", "2024-07", "DEP", 1, 1, 1, 1)
        + [("PAS_CRD_DEP", "DE_TOTAL", "2024-07", "5")]
    )
    assert len(transform(raw, {"LTAI"}, "2024-01", "2024-12")) == 1
