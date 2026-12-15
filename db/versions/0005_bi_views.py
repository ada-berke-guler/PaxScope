"""views for the Power BI report, in their own schema

A small star schema: two facts (monthly traffic from Eurostat, synthetic passenger mix)
around two dimensions (route, date). Building it here keeps the report free of joins and
clean-up steps, and the tests can check it.

Both facts use the column names "date" and "route_key" for their relationships.

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-15
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

VIEWS = {
    # One row per direction of a route. The market is the end outside Turkey.
    "route": """
        SELECT dep.iata_code || '-' || arr.iata_code AS route_key,
               dep.iata_code AS departure,
               arr.iata_code AS arrival,
               CASE WHEN arr.country_code = 'TR' THEN 'To Turkey' ELSE 'From Turkey' END
                   AS direction,
               market.iata_code AS market_airport,
               market.city AS market_city,
               market.country_name AS market_country
        FROM (SELECT DISTINCT dep_airport_key, arr_airport_key FROM fact_route_month) r
        JOIN dim_airport dep ON dep.airport_key = r.dep_airport_key
        JOIN dim_airport arr ON arr.airport_key = r.arr_airport_key
        JOIN dim_airport market ON market.airport_key =
            CASE WHEN arr.country_code = 'TR' THEN dep.airport_key ELSE arr.airport_key END
    """,
    # Whole years only, and no years without data: Power BI needs both to compare years.
    "date": """
        SELECT date, year, quarter, month, left(month_name, 3) AS month_short, weekday,
               weekday_name, is_school_holiday
        FROM dim_date
        WHERE year BETWEEN (SELECT extract(year FROM min(month_start)) FROM fact_route_month)
                       AND (SELECT extract(year FROM max(month_start)) FROM fact_route_month)
    """,
    # Real: Eurostat, per route and month. "date" is the first day of the month.
    "traffic": """
        SELECT dep.iata_code || '-' || arr.iata_code AS route_key,
               r.month_start AS date,
               r.passengers_on_board AS passengers,
               r.seats,
               r.flights
        FROM fact_route_month r
        JOIN dim_airport dep ON dep.airport_key = r.dep_airport_key
        JOIN dim_airport arr ON arr.airport_key = r.arr_airport_key
    """,
    # Synthetic: generated flights, summed per route and day to keep the report file small.
    "passenger_mix": """
        SELECT dep.iata_code || '-' || arr.iata_code AS route_key,
               f.flight_date AS date,
               sum(f.pax_male)::integer AS male,
               sum(f.pax_female)::integer AS female,
               sum(f.pax_child)::integer AS child,
               sum(f.pax_infant)::integer AS infant,
               sum(f.pax_total)::integer AS passengers,
               bool_and(f.is_synthetic) AS is_synthetic
        FROM fact_flight f
        JOIN dim_airport dep ON dep.airport_key = f.dep_airport_key
        JOIN dim_airport arr ON arr.airport_key = f.arr_airport_key
        GROUP BY 1, 2
    """,
}


def upgrade() -> None:
    op.execute("CREATE SCHEMA bi")
    for name, query in VIEWS.items():
        op.execute(f"CREATE VIEW bi.{name} AS {query}")


def downgrade() -> None:
    for name in VIEWS:
        op.execute(f"DROP VIEW bi.{name}")
    op.execute("DROP SCHEMA bi")
