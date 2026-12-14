"""SQL building blocks shared by the routers."""

from sqlalchemy import Float, Select, cast, select

from api.db import dim_aircraft, dim_airport, dim_carrier, fact_flight

dep = dim_airport.alias("dep")
arr = dim_airport.alias("arr")

f = fact_flight

LOAD_FACTOR = (cast(f.c.pax_male + f.c.pax_female + f.c.pax_child, Float) / f.c.seats).label(
    "load_factor"
)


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
