"""Views the Power BI report reads (schema "bi")."""

from collections import defaultdict

from sqlalchemy import text

from api.tests.data import FLIGHTS, ROUTES


def rows(db, query: str) -> list[dict]:
    return [dict(r) for r in db.execute(text(query)).mappings()]


def test_every_route_has_its_market_outside_turkey(db):
    routes = {r["route_key"]: r for r in rows(db, "SELECT * FROM bi.route")}
    assert set(routes) == {f"{dep}-{arr}" for dep, arr in ROUTES}
    for route in routes.values():
        to_turkey = route["arrival"] == "AYT"
        assert route["direction"] == ("To Turkey" if to_turkey else "From Turkey")
        assert route["market_airport"] == route["departure" if to_turkey else "arrival"]
    assert routes["AYT-DUS"]["market_country"] == "Germany"


def test_dates_are_whole_years_with_data(db):
    dates = [str(r["date"]) for r in rows(db, "SELECT date FROM bi.date ORDER BY date")]
    assert (len(dates), dates[0], dates[-1]) == (365, "2023-01-01", "2023-12-31")


def test_traffic_has_one_row_per_route_and_month(db):
    traffic = rows(db, "SELECT route_key, date FROM bi.traffic")
    assert sorted((r["route_key"], str(r["date"])) for r in traffic) == sorted(
        (f"{dep}-{arr}", "2023-02-01") for dep, arr in ROUTES
    )


def test_passenger_mix_adds_up_to_the_flights(db):
    names = ("male", "female", "child", "infant")
    expected = defaultdict(lambda: dict.fromkeys((*names, "passengers"), 0))
    for x in FLIGHTS:
        group = expected[f"{x['dep']}-{x['arr']}", x["date"]]
        for name in names:
            group[name] += x[name]
        group["passengers"] += x["total"]

    mix = rows(db, "SELECT * FROM bi.passenger_mix")
    assert all(r["is_synthetic"] for r in mix)
    actual = {
        (r["route_key"], str(r["date"])): {n: r[n] for n in (*names, "passengers")} for r in mix
    }
    assert len(actual) == len(mix)
    assert actual == expected
