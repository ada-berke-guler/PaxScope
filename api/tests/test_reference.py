"""/health, /meta, /airports and CORS."""

import pytest
from sqlalchemy import create_engine

from api.routers import health
from api.settings import get_settings
from api.tests.data import FLIGHTS


def codes(client, **params):
    response = client.get("/airports", params=params)
    assert response.status_code == 200, response.text
    return [x["iata"] for x in response.json()]


def test_health_ok(client, test_engine, monkeypatch):
    monkeypatch.setattr(health, "get_engine", lambda: test_engine)
    response = client.get("/health")
    assert (response.status_code, response.json()) == (200, {"status": "ok", "database": "ok"})


def test_health_reports_a_database_outage(client, monkeypatch):
    # Port 1 refuses connections.
    down = create_engine("postgresql+psycopg://x:x@127.0.0.1:1/x?connect_timeout=2")
    monkeypatch.setattr(health, "get_engine", lambda: down)
    response = client.get("/health")
    assert (response.status_code, response.json()["database"]) == (503, "down")


def test_meta(client):
    body = client.get("/meta").json()
    assert [x["code"] for x in body["carriers"]] == ["AR7", "MR7", "SV7"]
    assert [x["type_code"] for x in body["aircraft"]] == ["319", "320", "738"]  # by seats
    assert [x["iata"] for x in body["airports"]] == ["AMS", "AYT", "BRU", "DTM", "DUS"]
    assert body["date_range"] == {"min": "2023-02-01", "max": "2023-02-28"}
    assert body["total_flights"] == len(FLIGHTS)
    assert body["is_synthetic"] is True


def test_airport_search_ranking(client):
    assert codes(client, q="dus") == ["DUS"]
    assert codes(client, q="ams") == ["AMS"]
    assert codes(client, q="d") == ["DTM", "DUS", "AMS"]  # IATA prefix, then "Amsterdam"
    assert codes(client, q="Antal") == ["AYT"]
    assert codes(client, q="düss") == ["DUS"]


def test_airport_search_options(client):
    assert codes(client, q="dub") == []
    assert codes(client, q="dub", served_only=False) == ["DUB"]
    assert len(codes(client, q="airport", limit=2)) == 2


@pytest.mark.parametrize("q", ["%", "_", "\\"])
def test_airport_search_wildcards_are_literal(client, q):
    assert codes(client, q=q) == []


@pytest.mark.parametrize("query", ["", "q=", "q=d&limit=0", "q=d&limit=51", "q=%00"])
def test_airport_search_invalid(client, query):
    assert client.get(f"/airports?{query}").status_code == 422


def test_cors_allows_only_configured_origins(client):
    allowed = get_settings().cors_origin_list[0]
    header = "access-control-allow-origin"
    assert client.get("/meta", headers={"Origin": allowed}).headers[header] == allowed
    assert header not in client.get("/meta", headers={"Origin": "https://evil.test"}).headers
