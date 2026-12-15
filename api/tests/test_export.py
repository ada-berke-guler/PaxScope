"""/flights/export.csv: same filters and order as the table, but all rows."""

import csv
import io

import pytest

from api import csv_export
from api.tests.data import CARRIERS, FLIGHTS


def export(client, **params) -> list[dict]:
    response = client.get("/flights/export.csv", params=params)
    assert response.status_code == 200
    text = response.content.decode("utf-8")
    assert text.startswith("﻿")
    return list(csv.DictReader(io.StringIO(text.removeprefix("﻿"), newline="")))


def expected_row(flight: dict) -> dict:
    row = flight | {
        "carrier_name": dict(CARRIERS)[flight["carrier"]],
        "load_factor": round(flight["load_factor"], 4),
    }
    return {name: str(row[name]) for name in csv_export.COLUMNS}


# 1 and 7 split the result into many chunks, 448 is exactly one full chunk.
@pytest.mark.parametrize("chunk_rows", [1, 7, len(FLIGHTS), 2000])
def test_exports_every_flight_once(client, monkeypatch, chunk_rows):
    monkeypatch.setattr(csv_export, "CHUNK_ROWS", chunk_rows)
    in_order = sorted(FLIGHTS, key=lambda x: (x["date"], x["carrier"], x["flight_no"]))
    assert export(client) == [expected_row(x) for x in in_order]


def test_filters_and_sorting_match_the_table(client):
    params = {"dep": "DUS", "min_lf": 0.5, "sort": "total", "order": "desc"}
    table = client.get("/flights", params=params | {"page_size": 200}).json()
    assert 0 < table["total"] <= 200
    assert export(client, **params) == [expected_row(x) for x in table["items"]]


def test_every_row_is_marked_synthetic(client):
    assert {row["is_synthetic"] for row in export(client)} == {"True"}


def test_no_match_gives_only_the_header(client):
    response = client.get("/flights/export.csv", params={"dep": "DUB"})
    assert response.text.removeprefix("﻿") == ",".join(csv_export.COLUMNS) + "\r\n"


def test_is_a_download(client):
    headers = client.get("/flights/export.csv", params={"date": "2023-02-16"}).headers
    assert headers["content-type"] == "text/csv; charset=utf-8"
    assert headers["content-disposition"].startswith("attachment;")
    assert "simulated" in headers["content-disposition"]


def test_invalid_filter_is_rejected(client):
    assert client.get("/flights/export.csv", params={"window_days": 3}).status_code == 422
