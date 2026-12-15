"""/flights, /flights/summary and /flights/{id}: filters, sorting, pagination."""

import pytest

from api.tests.data import FLIGHTS, expected_summary

PAGE_SIZE = 70  # does not divide the number of flights, so the last page is partial

FILTERS = {
    "none": ({}, lambda x: True),
    "one day": ({"date": "2023-02-16"}, lambda x: x["date"] == "2023-02-16"),
    "A1: 16 February ±7 is 9 to 23 February": (
        {"date": "2023-02-16", "window_days": 7},
        lambda x: "2023-02-09" <= x["date"] <= "2023-02-23",
    ),
    "window starts before the data": (
        {"date": "2023-02-01", "window_days": 2},
        lambda x: x["date"] <= "2023-02-03",
    ),
    "carrier": ({"carrier": "SV7"}, lambda x: x["carrier"] == "SV7"),
    "codes are case-insensitive": (
        {"carrier": "ar7", "dep": "dus"},
        lambda x: x["carrier"] == "AR7" and x["dep"] == "DUS",
    ),
    "A2: one flight number ±7 days": (
        {"carrier": "AR7", "flight_no": "1000", "date": "2023-02-10", "window_days": 7},
        lambda x: x["carrier"] == "AR7"
        and x["flight_no"] == "1000"
        and "2023-02-03" <= x["date"] <= "2023-02-17",
    ),
    "route": (
        {"dep": "AYT", "arr": "DUS"},
        lambda x: (x["dep"], x["arr"]) == ("AYT", "DUS"),
    ),
    "aircraft": ({"aircraft": "320"}, lambda x: x["aircraft"] == "320"),
    "passenger range": (
        {"min_total": 90, "max_total": 150},
        lambda x: 90 <= x["total"] <= 150,
    ),
    "load factor limits are inclusive": (
        {"min_lf": 0.9, "max_lf": 0.9},
        lambda x: x["load_factor"] == 0.9,
    ),
    "load factor range": (
        {"min_lf": 0.5, "max_lf": 0.9},
        lambda x: 0.5 <= x["load_factor"] <= 0.9,
    ),
}
# Well-formed requests that match nothing.
EMPTY = {
    "unknown airport": {"dep": "ZZZ"},
    "unknown aircraft": {"aircraft": "ZZZ"},
    "unknown carrier": {"carrier": "ZZ9"},
    "last possible date": {"date": "9999-12-31", "window_days": 7},
    "first possible date": {"date": "0001-01-01", "window_days": 7},
}


def get(client, path, **params):
    response = client.get(path, params=params)
    assert response.status_code == 200, response.text
    return response.json()


def all_pages(client, **params):
    items, page = [], 1
    while True:
        body = get(client, "/flights", **params, page=page, page_size=PAGE_SIZE)
        if not body["items"]:
            assert body["total"] == len(items)
            return items
        items += body["items"]
        page += 1


def without_names(flight):
    return {k: v for k, v in flight.items() if k != "carrier_name"}


@pytest.mark.parametrize(("params", "matches"), FILTERS.values(), ids=FILTERS.keys())
def test_filters(client, params, matches):
    expected = [x for x in FLIGHTS if matches(x)]
    assert expected, "the test data has no flight for this filter"

    items = all_pages(client, **params)
    by_id = {x["id"]: x for x in expected}
    assert len(items) == len(expected)
    assert {x["id"]: without_names(x) for x in items} == by_id

    assert get(client, "/flights/summary", **params) == pytest.approx(expected_summary(expected))


@pytest.mark.parametrize("params", EMPTY.values(), ids=EMPTY.keys())
def test_no_match_is_an_empty_result(client, params):
    body = get(client, "/flights", **params)
    assert (body["items"], body["total"]) == ([], 0)
    assert get(client, "/flights/summary", **params) == expected_summary([])


@pytest.mark.parametrize("order", ["asc", "desc"])
@pytest.mark.parametrize(
    "sort",
    ["carrier", "flight_no", "dep", "arr", "date", "aircraft", "seats"]
    + ["male", "female", "child", "infant", "total", "load_factor"],
)
def test_sorting_is_complete_across_pages(client, sort, order):
    items = all_pages(client, sort=sort, order=order)
    values = [x[sort] for x in items]
    assert values == sorted(values, reverse=order == "desc")
    # Ties must not repeat or drop a flight between pages.
    assert sorted(x["id"] for x in items) == sorted(x["id"] for x in FLIGHTS)


def test_default_order_and_page_size(client):
    body = get(client, "/flights")
    expected = sorted(FLIGHTS, key=lambda x: (x["date"], x["carrier"], x["flight_no"]))
    assert [x["id"] for x in body["items"]] == [x["id"] for x in expected[:50]]
    assert (body["page"], body["page_size"], body["total"]) == (1, 50, len(FLIGHTS))


@pytest.mark.parametrize("path", ["/flights", "/flights/summary"])
@pytest.mark.parametrize(
    "query",
    [
        "window_days=3",  # without date
        "date=2023-02-16&window_days=8",
        "date=2023-02-16&window_days=-1",
        "date=2023-02-30",
        "dep=AY",
        "carrier=AR7X",
        "flight_no=1'--",
        "flight_no=1%00",
        "min_total=10&max_total=5",
        "min_total=99999999999",
        "min_lf=90",  # a percentage instead of 0 to 1
        "min_lf=nan",
        "min_lf=0.9&max_lf=0.1",
    ],
)
def test_invalid_filters_are_rejected(client, path, query):
    assert client.get(f"{path}?{query}").status_code == 422


@pytest.mark.parametrize(
    "query",
    ["sort=flight_id", "sort=total;drop", "order=up", "page=0", "page_size=0", "page_size=201"],
)
def test_invalid_paging_and_sorting_are_rejected(client, query):
    assert client.get(f"/flights?{query}").status_code == 422


def test_flight_detail(client):
    flight = FLIGHTS[0]
    body = get(client, f"/flights/{flight['id']}")
    assert without_names(body) == flight
    assert body["carrier_name"] in {"Aurelia Air", "Meridia Air", "Sunvale Airways"}


@pytest.mark.parametrize("path", ["/flights/{}", "/flights/{}/similar"])
def test_unknown_flight(client, path):
    assert client.get(path.format(999_999)).status_code == 404
    assert client.get(path.format(0)).status_code == 422
    assert client.get(path.format(10**30)).status_code == 422
