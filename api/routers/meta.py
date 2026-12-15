from fastapi import APIRouter, Depends
from sqlalchemy import Connection, func, select

from api.db import dim_aircraft, dim_airport, dim_carrier, fact_flight, get_conn
from api.queries import served_airport_keys
from api.routers.airports import airport_columns
from api.schemas import Meta

router = APIRouter(tags=["meta"])

NOTICE = (
    "Monthly route totals are real (Eurostat). Individual flights, flight numbers and "
    "passenger mix are simulated and add up exactly to those totals. Airlines are fictional."
)


@router.get("/meta", response_model=Meta)
def meta(conn: Connection = Depends(get_conn)):
    """Lists for the filter dropdowns and the data period."""
    carriers = conn.execute(
        select(dim_carrier.c.carrier_code.label("code"), dim_carrier.c.name).order_by("code")
    ).mappings()
    aircraft = conn.execute(
        select(dim_aircraft.c.type_code, dim_aircraft.c.name, dim_aircraft.c.seats).order_by(
            dim_aircraft.c.seats, dim_aircraft.c.type_code
        )
    ).mappings()

    airports = conn.execute(
        select(*airport_columns())
        .where(dim_airport.c.airport_key.in_(served_airport_keys()))
        .order_by(dim_airport.c.iata_code)
    ).mappings()

    stats = conn.execute(
        select(
            func.min(fact_flight.c.flight_date).label("min"),
            func.max(fact_flight.c.flight_date).label("max"),
            func.count().label("n"),
            func.coalesce(func.bool_and(fact_flight.c.is_synthetic), True).label("synthetic"),
        )
    ).one()

    return Meta(
        carriers=list(carriers),
        aircraft=list(aircraft),
        airports=list(airports),
        date_range={"min": stats.min, "max": stats.max},
        total_flights=stats.n,
        is_synthetic=stats.synthetic,
        notice=NOTICE,
    )
