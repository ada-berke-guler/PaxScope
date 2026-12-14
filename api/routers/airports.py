from fastapi import APIRouter, Depends, Query
from sqlalchemy import Connection, Select, case, func, or_, select, union

from api.db import dim_airport, fact_route_month, get_conn
from api.schemas import Airport

router = APIRouter(tags=["airports"])

a = dim_airport


def served_airport_keys() -> Select:
    """Airports with flights. Synthetic flights exist for every route-month, so the
    1,500-row monthly table answers this instead of the 150,000-row flight table."""
    rm = fact_route_month
    keys = union(select(rm.c.dep_airport_key), select(rm.c.arr_airport_key)).subquery()
    return select(keys.c[0])


def airport_columns():
    return (
        a.c.iata_code.label("iata"),
        a.c.icao_code.label("icao"),
        a.c.name,
        a.c.city,
        a.c.country_code,
        a.c.country_name,
    )


@router.get("/airports", response_model=list[Airport])
def search_airports(
    q: str = Query(min_length=1, max_length=50, description="IATA code, city or airport name"),
    served_only: bool = Query(True, description="Only airports that have flights in the data"),
    limit: int = Query(10, ge=1, le=50),
    conn: Connection = Depends(get_conn),
):
    """Autocomplete (A7). Best matches first: exact IATA, IATA prefix, city prefix, name."""
    term = q.strip().lower()
    # Escape LIKE wildcards so "%" or "_" in the input are matched literally.
    like = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    iata = func.lower(a.c.iata_code)
    city = func.lower(func.coalesce(a.c.city, ""))
    name = func.lower(a.c.name)

    rank = case(
        (iata == term, 0),
        (iata.like(f"{like}%", escape="\\"), 1),
        (city.like(f"{like}%", escape="\\"), 2),
        else_=3,
    )
    stmt = (
        select(*airport_columns())
        .where(
            or_(
                iata.like(f"{like}%", escape="\\"),
                city.like(f"{like}%", escape="\\"),
                name.like(f"%{like}%", escape="\\"),
            )
        )
        .order_by(rank, a.c.iata_code)
        .limit(limit)
    )
    if served_only:
        stmt = stmt.where(a.c.airport_key.in_(served_airport_keys()))
    return list(conn.execute(stmt).mappings())
