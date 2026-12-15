"""SQL building blocks shared by the routers."""

from sqlalchemy import Float, Select, cast, func, select, union

from api.db import dim_aircraft, dim_airport, dim_carrier, fact_flight, fact_route_month

dep = dim_airport.alias("dep")
arr = dim_airport.alias("arr")

f = fact_flight

LOAD_FACTOR = (cast(f.c.pax_male + f.c.pax_female + f.c.pax_child, Float) / f.c.seats).label(
    "load_factor"
)


def served_airport_keys() -> Select:
    """Airports with flights. Synthetic flights exist for every route-month, so the
    1,500-row monthly table answers this instead of the 150,000-row flight table."""
    rm = fact_route_month
    keys = union(select(rm.c.dep_airport_key), select(rm.c.arr_airport_key)).subquery()
    return select(keys.c[0])


def flight_select() -> Select:
    """One row per flight, with codes instead of keys. Column names match schemas.Flight."""
    return (
        select(
            f.c.flight_id.label("id"),
            f.c.carrier_code.label("carrier"),
            dim_carrier.c.name.label("carrier_name"),
            f.c.flight_no,
            dep.c.iata_code.label("dep"),
            arr.c.iata_code.label("arr"),
            f.c.flight_date.label("date"),
            dim_aircraft.c.type_code.label("aircraft"),
            f.c.seats,
            f.c.pax_male.label("male"),
            f.c.pax_female.label("female"),
            f.c.pax_child.label("child"),
            f.c.pax_infant.label("infant"),
            f.c.pax_total.label("total"),
            LOAD_FACTOR,
            f.c.is_synthetic,
        )
        .select_from(f)
        .join(dim_carrier, dim_carrier.c.carrier_code == f.c.carrier_code)
        .join(dep, dep.c.airport_key == f.c.dep_airport_key)
        .join(arr, arr.c.airport_key == f.c.arr_airport_key)
        .join(dim_aircraft, dim_aircraft.c.aircraft_key == f.c.aircraft_key)
    )


def summary_select() -> Select:
    """Totals over a set of flights. Column names match schemas.FlightSummary.

    Ratios are sums divided by sums, so a large aircraft weighs more than a small one.
    Averaging the per-flight load factors would treat both the same. With no flights
    the sums are NULL, and so are the ratios.
    """
    total = func.sum(f.c.pax_total)
    seated = func.sum(f.c.pax_male + f.c.pax_female + f.c.pax_child)
    return select(
        func.count().label("total_flights"),
        func.coalesce(total, 0).label("total_passengers"),
        (cast(total, Float) / func.nullif(func.count(), 0)).label("avg_passengers"),
        (cast(seated, Float) / func.sum(f.c.seats)).label("load_factor"),
        (cast(func.sum(f.c.pax_child + f.c.pax_infant), Float) / func.nullif(total, 0)).label(
            "child_infant_ratio"
        ),
    ).select_from(f)
