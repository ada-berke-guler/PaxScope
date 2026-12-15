from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import ColumnElement, Connection, RowMapping, extract, func, select

from api.csv_export import csv_chunks
from api.db import get_conn
from api.filters import (
    MAX_WINDOW_DAYS,
    SORT_COLUMNS,
    FlightExportParams,
    FlightFilters,
    FlightListParams,
    date_window,
)
from api.queries import f, flight_select, summary_select
from api.schemas import Deviation, Flight, FlightPage, FlightSummary, SimilarFlights

router = APIRouter(prefix="/flights", tags=["flights"])

NOT_FOUND = {404: {"description": "Not found"}}
FlightId = Annotated[int, Path(ge=1, le=2**53 - 1)]


def fetch_flight(conn: Connection, flight_id: int) -> RowMapping:
    row = conn.execute(flight_select().where(f.c.flight_id == flight_id)).mappings().first()
    if row is None:
        raise HTTPException(status_code=404, detail=f"Flight {flight_id} not found")
    return row


def fetch_summary(conn: Connection, where: list[ColumnElement[bool]]) -> FlightSummary:
    return FlightSummary(**conn.execute(summary_select().where(*where)).mappings().one())


@router.get("", response_model=FlightPage)
def list_flights(
    params: Annotated[FlightListParams, Query()], conn: Connection = Depends(get_conn)
):
    """Flight table: filters (A1-A3), sorting (U2) and server-side pagination (U3)."""
    where = params.conditions(conn)
    order = params.order_by(conn)

    # 1. Count and pick the page using fact_flight only (narrow, indexed, no joins).
    total = conn.execute(select(func.count()).select_from(f).where(*where)).scalar_one()
    page_ids = (
        select(f.c.flight_id)
        .where(*where)
        .order_by(*order)
        .limit(params.page_size)
        .offset((params.page - 1) * params.page_size)
        .subquery()
    )
    # 2. Join all dimension tables for the rows on this page only.
    rows = conn.execute(
        flight_select().join(page_ids, page_ids.c.flight_id == f.c.flight_id).order_by(*order)
    ).mappings()
    return FlightPage(items=list(rows), total=total, page=params.page, page_size=params.page_size)


# The fixed paths must stay above /{flight_id}, otherwise they would be read as a flight id.
@router.get("/summary", response_model=FlightSummary)
def summarize_flights(
    filters: Annotated[FlightFilters, Query()], conn: Connection = Depends(get_conn)
):
    """Summary cards for the same filters as /flights."""
    return fetch_summary(conn, filters.conditions(conn))


@router.get(
    "/export.csv",
    response_class=StreamingResponse,
    responses={200: {"content": {"text/csv": {}}, "description": "CSV file"}},
)
def export_flights(
    params: Annotated[FlightExportParams, Query()], conn: Connection = Depends(get_conn)
):
    """All flights matching the filters as a CSV file (U6), in the order of the table."""
    stmt = flight_select().where(*params.conditions(conn)).order_by(*params.order_by(conn))
    return StreamingResponse(
        csv_chunks(conn, stmt),
        media_type="text/csv; charset=utf-8",
        # The name says it too: the file leaves the app and its "simulated" label behind.
        headers={"Content-Disposition": 'attachment; filename="paxscope_simulated_flights.csv"'},
    )


@router.get("/{flight_id}", response_model=Flight, responses=NOT_FOUND)
def get_flight(flight_id: FlightId, conn: Connection = Depends(get_conn)):
    return fetch_flight(conn, flight_id)


@router.get("/{flight_id}/similar", response_model=SimilarFlights, responses=NOT_FOUND)
def similar_flights(
    flight_id: FlightId,
    by: Literal["route", "flight_no", "weekday"] = Query(
        "route",
        description=(
            "route: same departure and arrival. flight_no: same carrier and flight number. "
            "weekday: same route on the same day of the week."
        ),
    ),
    window_days: int = Query(MAX_WINDOW_DAYS, ge=0, le=MAX_WINDOW_DAYS),
    conn: Connection = Depends(get_conn),
):
    """Similar flights within ±N days, and how far this flight is from their average (A4).

    The flight itself is not part of the group, so it does not pull the average towards itself.
    """
    flight = fetch_flight(conn, flight_id)
    date_from, date_to = date_window(flight["date"], window_days)

    where = [f.c.flight_date.between(date_from, date_to), f.c.flight_id != flight_id]
    if by == "flight_no":
        where += [f.c.carrier_code == flight["carrier"], f.c.flight_no == flight["flight_no"]]
    else:
        keys = conn.execute(
            select(f.c.dep_airport_key, f.c.arr_airport_key).where(f.c.flight_id == flight_id)
        ).one()
        where += [
            f.c.dep_airport_key == keys.dep_airport_key,
            f.c.arr_airport_key == keys.arr_airport_key,
        ]
    if by == "weekday":
        where.append(extract("isodow", f.c.flight_date) == flight["date"].isoweekday())

    items = conn.execute(flight_select().where(*where).order_by(*SORT_COLUMNS["date"])).mappings()
    group = fetch_summary(conn, where)
    deviation = None
    if group.total_flights:
        deviation = Deviation(
            total=flight["total"] - group.avg_passengers,
            load_factor=flight["load_factor"] - group.load_factor,
        )
    return SimilarFlights(
        flight=flight,
        by=by,
        date_from=date_from,
        date_to=date_to,
        group=group,
        deviation=deviation,
        items=list(items),
    )
