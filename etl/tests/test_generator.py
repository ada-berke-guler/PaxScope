from datetime import date

import numpy as np
import pandas as pd
import pytest

from etl.settings import load_config
from etl.synthetic.generator import (
    Aircraft,
    CalibrationError,
    Carrier,
    MixConfig,
    RouteMonth,
    allocate,
    build_route_months,
    calibration_errors,
    daily_counts,
    generate,
    generate_route_month,
    seat_mix,
)
from etl.synthetic.load import load_inputs

AIRCRAFT, CARRIERS, CFG = load_inputs(seed=42)
LEVELS = sorted({a.seats for a in AIRCRAFT})


def _rm(**kw) -> RouteMonth:
    base = dict(
        route_month_id=1,
        dep_iata="DUS",
        arr_iata="AYT",
        dep_airport_key=10,
        arr_airport_key=20,
        home_country="DE",
        outbound=True,
        pair_index=3,
        month_start=date(2023, 7, 1),
        passengers=95602,
        seats=101452,
        flights=474,
    )
    return RouteMonth(**{**base, **kw})


# ---------- allocate ----------


def test_allocate_sums_exactly_and_respects_caps():
    rng = np.random.default_rng(0)
    for _ in range(200):
        n = rng.integers(1, 50)
        caps = rng.integers(0, 200, n)
        total = int(rng.integers(0, caps.sum() + 1))
        out = allocate(total, rng.random(n), caps)
        assert out.sum() == total
        assert (out >= 0).all() and (out <= caps).all()


def test_allocate_full_load():
    caps = np.array([10, 20, 30])
    assert allocate(60, np.array([5.0, 1.0, 1.0]), caps).tolist() == [10, 20, 30]


def test_allocate_impossible_total_raises():
    with pytest.raises(CalibrationError):
        allocate(61, np.ones(3), np.array([10, 20, 30]))


# ---------- schedule and aircraft ----------


def test_daily_counts_total_and_weekly_program():
    rng = np.random.default_rng(1)
    days, counts = daily_counts(474, 2023, 7, CFG.weekday_weights, rng)
    assert len(days) == 31
    assert counts.sum() == 474
    # Base program: all Saturdays differ by at most one extra flight.
    saturdays = counts[[d.isoweekday() == 6 for d in days]]
    assert saturdays.max() - saturdays.min() <= 1
    # Weekends are busier than Tuesdays.
    tuesdays = counts[[d.isoweekday() == 2 for d in days]]
    assert saturdays.mean() > tuesdays.mean()


def test_seat_mix_matches_average():
    rng = np.random.default_rng(2)
    seats = seat_mix(474, 101452 / 474, LEVELS, rng)
    assert abs(seats.sum() - 101452) <= max(LEVELS)


# ---------- one route-month ----------


def test_route_month_is_calibrated():
    rm = _rm()
    df = generate_route_month(rm, AIRCRAFT, CARRIERS, CFG)
    pax = df[["pax_male", "pax_female", "pax_child", "pax_infant"]].sum(axis=1)
    assert len(df) == rm.flights
    assert pax.sum() == rm.passengers
    assert set(df["flight_date"].map(lambda d: d.month)) == {7}


def test_nobody_without_a_seat_except_infants():
    # 100% load factor, the hardest case.
    rm = _rm(passengers=101452, seats=101452)
    df = generate_route_month(rm, AIRCRAFT, CARRIERS, CFG)
    seated = df["pax_male"] + df["pax_female"] + df["pax_child"]
    assert (seated <= df["seats"]).all()
    assert (df["pax_infant"] <= df["pax_male"] + df["pax_female"]).all()
    assert df[["pax_male", "pax_female", "pax_child", "pax_infant"]].to_numpy().sum() == 101452


def test_same_seed_same_data_other_seed_other_data():
    a = generate_route_month(_rm(), AIRCRAFT, CARRIERS, CFG)
    b = generate_route_month(_rm(), AIRCRAFT, CARRIERS, CFG)
    pd.testing.assert_frame_equal(a, b)
    other = MixConfig.from_dict(load_config("pax_mix"), seed=7)
    c = generate_route_month(_rm(), AIRCRAFT, CARRIERS, other)
    assert not a["pax_child"].equals(c["pax_child"])


def test_flight_numbers_repeat_weekly_and_are_unique_per_day():
    df = generate_route_month(_rm(), AIRCRAFT, CARRIERS, CFG)
    assert not df.duplicated(["carrier_code", "flight_no", "flight_date"]).any()
    # The first slot flies every day of the month under the same number.
    first = df[df["flight_no"] == "1300"]
    assert first["flight_date"].nunique() == 31
    assert first["carrier_code"].nunique() == 1
    # Outbound numbers are even, return flights odd.
    assert (df["flight_no"].astype(int) % 2 == 0).all()
    back = generate_route_month(_rm(outbound=False), AIRCRAFT, CARRIERS, CFG)
    assert (back["flight_no"].astype(int) % 2 == 1).all()


def test_school_holidays_have_more_children():
    july = generate_route_month(_rm(month_start=date(2023, 7, 1)), AIRCRAFT, CARRIERS, CFG)
    june = generate_route_month(_rm(month_start=date(2023, 6, 1)), AIRCRAFT, CARRIERS, CFG)

    def share(df):
        return df["pax_child"].sum() / df[["pax_male", "pax_female", "pax_child"]].to_numpy().sum()

    assert share(july) > share(june) * 1.5


def test_small_route_with_few_flights():
    df = generate_route_month(_rm(passengers=900, seats=1100, flights=6), AIRCRAFT, CARRIERS, CFG)
    assert len(df) == 6
    assert df[["pax_male", "pax_female", "pax_child", "pax_infant"]].to_numpy().sum() == 900


# ---------- whole run ----------


def test_generate_many_route_months_and_calibration_check():
    src = pd.DataFrame(
        [
            (1, "DUS", "AYT", "DE", "TR", 10, 20, date(2024, 1, 1), 10000, 12000, 60),
            (2, "AYT", "DUS", "TR", "DE", 20, 10, date(2024, 1, 1), 9000, 12000, 60),
            (3, "AMS", "AYT", "NL", "TR", 30, 20, date(2024, 2, 1), 5000, 5600, 30),
            (4, "AMS", "AYT", "NL", "TR", 30, 20, date(2024, 3, 1), None, None, None),
        ],
        columns=[
            "route_month_id",
            "dep_iata",
            "arr_iata",
            "dep_country",
            "arr_country",
            "dep_airport_key",
            "arr_airport_key",
            "month_start",
            "passengers_on_board",
            "seats",
            "flights",
        ],
    )
    rms, skipped = build_route_months(src, {"AYT"})
    assert skipped == 1
    # DUS->AYT and AYT->DUS share an airport pair, so they share flight number blocks.
    assert rms[0].pair_index == rms[1].pair_index
    assert rms[1].home_country == "DE" and not rms[1].outbound

    flights = generate(rms, AIRCRAFT, CARRIERS, CFG)
    assert calibration_errors(flights, rms).empty

    broken = flights.copy()
    broken.loc[0, "pax_male"] += 1
    assert len(calibration_errors(broken, rms)) == 1


def test_carrier_shares_are_valid():
    assert abs(sum(c.share for c in CARRIERS) - 1.0) < 1e-9
    assert isinstance(CARRIERS[0], Carrier) and isinstance(AIRCRAFT[0], Aircraft)
