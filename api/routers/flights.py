from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import Connection, func, select

from api.db import get_conn
from api.queries import f, flight_select
from api.schemas import Flight, FlightPage

router = APIRouter(prefix="/flights", tags=["flights"])

DEFAULT_PAGE_SIZE = 50
MAX_PAGE_SIZE = 200


@router.get("", response_model=FlightPage)
def list_flights(
    date_: date | None = Query(None, alias="date", description="Flight date (YYYY-MM-DD)"),
    page: int = Query(1, ge=1),
    page_size: int = Query(DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    conn: Connection = Depends(get_conn),
):
    """Flight table with server-side pagination (U3). Filters and sorting come in the next step."""
    where = []
    if date_ is not None:
        where.append(f.c.flight_date == date_)
    order = [f.c.flight_date, f.c.carrier_code, f.c.flight_no]

    # 1. Count and pick the page using fact_flight only (narrow, indexed, no joins).
    total = conn.execute(select(func.count()).select_from(f).where(*where)).scalar_one()
    page_ids = (
        select(f.c.flight_id)
        .where(*where)
        .order_by(*order)
        .limit(page_size)
        .offset((page - 1) * page_size)
        .subquery()
    )
    # 2. Join the dimension tables for the 50 rows on this page only.
    rows = conn.execute(
        flight_select().join(page_ids, page_ids.c.flight_id == f.c.flight_id).order_by(*order)
    ).mappings()
    return FlightPage(items=list(rows), total=total, page=page, page_size=page_size)


@router.get("/{flight_id}", response_model=Flight, responses={404: {"description": "Not found"}})
def get_flight(flight_id: int, conn: Connection = Depends(get_conn)):
    row = conn.execute(flight_select().where(f.c.flight_id == flight_id)).mappings().first()
    if row is None:
        raise HTTPException(status_code=404, detail=f"Flight {flight_id} not found")
    return row
