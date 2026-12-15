"""/flights/{id}/similar (A4)."""

import datetime as dt

import pytest

from api.tests.data import FLIGHTS, expected_summary


def days_apart(a, b):
    return (dt.date.fromisoformat(a["date"]) - dt.date.fromisoformat(b["date"])).days


SAME = {
    "route": lambda a, b: (a["dep"], a["arr"]) == (b["dep"], b["arr"]),
    "flight_no": lambda a, b: (a["carrier"], a["flight_no"]) == (b["carrier"], b["flight_no"]),
    "weekday": lambda a, b: SAME["route"](a, b) and days_apart(a, b) % 7 == 0,
}


@pytest.mark.parametrize("window_days", [0, 3, 7])
@pytest.mark.parametrize("by", SAME)
def test_group_and_deviation(client, by, window_days):
    for flight in FLIGHTS[:5]:
        expected = [
            x
            for x in FLIGHTS
            if x["id"] != flight["id"]
            and abs(days_apart(x, flight)) <= window_days
            and SAME[by](x, flight)
        ]
        response = client.get(
            f"/flights/{flight['id']}/similar", params={"by": by, "window_days": window_days}
        )
        assert response.status_code == 200
        body = response.json()

        assert body["flight"]["id"] == flight["id"]
        assert {x["id"] for x in body["items"]} == {x["id"] for x in expected}
        summary = expected_summary(expected)
        assert body["group"] == pytest.approx(summary)
        if expected:
            assert body["deviation"] == pytest.approx(
                {
                    "total": flight["total"] - summary["avg_passengers"],
                    "load_factor": flight["load_factor"] - summary["load_factor"],
                }
            )
        else:
            assert body["deviation"] is None


def test_defaults_to_same_route_within_7_days(client):
    path = f"/flights/{FLIGHTS[0]['id']}/similar"
    assert client.get(path).json() == client.get(f"{path}?by=route&window_days=7").json()


@pytest.mark.parametrize("query", ["by=aircraft", "window_days=8", "window_days=-1"])
def test_invalid_parameters(client, query):
    assert client.get(f"/flights/1/similar?{query}").status_code == 422
