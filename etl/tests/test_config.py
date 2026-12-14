from etl.dimensions.static import (
    FICTIONAL_CARRIER_CODE,
    aircraft_rows,
    carrier_rows,
    source_rows,
)


def test_carrier_codes_are_fictional():
    rows = carrier_rows()
    assert len(rows) >= 2
    for r in rows:
        assert FICTIONAL_CARRIER_CODE.match(r["carrier_code"])
        assert r["is_fictional"] is True


def test_carrier_codes_and_names_are_unique():
    rows = carrier_rows()
    assert len({r["carrier_code"] for r in rows}) == len(rows)
    assert len({r["name"] for r in rows}) == len(rows)


def test_aircraft_config():
    rows = aircraft_rows()
    codes = [r["type_code"] for r in rows]
    assert len(set(codes)) == len(codes)
    assert all(isinstance(c, str) for c in codes)  # "320" must not become the int 320
    assert all(100 < r["seats"] < 300 for r in rows)


def test_sources_have_license_notes():
    assert all(s["license_note"] for s in source_rows())
