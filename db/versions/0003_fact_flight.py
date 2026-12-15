"""fact_flight: synthetic flight-level data

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-14
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "fact_flight",
        sa.Column("flight_id", sa.BigInteger, sa.Identity(), primary_key=True),
        sa.Column(
            "carrier_code",
            sa.String(3),
            sa.ForeignKey("dim_carrier.carrier_code"),
            nullable=False,
        ),
        sa.Column("flight_no", sa.Text, nullable=False),
        sa.Column(
            "dep_airport_key", sa.Integer, sa.ForeignKey("dim_airport.airport_key"), nullable=False
        ),
        sa.Column(
            "arr_airport_key", sa.Integer, sa.ForeignKey("dim_airport.airport_key"), nullable=False
        ),
        sa.Column("flight_date", sa.Date, sa.ForeignKey("dim_date.date"), nullable=False),
        sa.Column(
            "aircraft_key", sa.Integer, sa.ForeignKey("dim_aircraft.aircraft_key"), nullable=False
        ),
        sa.Column("seats", sa.SmallInteger, nullable=False),
        sa.Column("pax_male", sa.SmallInteger, nullable=False),
        sa.Column("pax_female", sa.SmallInteger, nullable=False),
        sa.Column("pax_child", sa.SmallInteger, nullable=False),
        sa.Column("pax_infant", sa.SmallInteger, nullable=False),
        sa.Column(
            "pax_total",
            sa.SmallInteger,
            sa.Computed("pax_male + pax_female + pax_child + pax_infant", persisted=True),
        ),
        sa.Column("is_synthetic", sa.Boolean, nullable=False, server_default=sa.true()),
        # Which real monthly total this flight was calibrated to.
        sa.Column(
            "route_month_id",
            sa.BigInteger,
            sa.ForeignKey("fact_route_month.route_month_id", ondelete="CASCADE"),
        ),
        sa.UniqueConstraint("carrier_code", "flight_no", "flight_date", name="uq_fact_flight"),
        sa.CheckConstraint(
            "pax_male >= 0 AND pax_female >= 0 AND pax_child >= 0 AND pax_infant >= 0",
            name="ck_fact_flight_non_negative",
        ),
        sa.CheckConstraint("seats > 0", name="ck_fact_flight_seats_positive"),
        # Infants sit on a lap, everyone else needs a seat.
        sa.CheckConstraint(
            "pax_male + pax_female + pax_child <= seats", name="ck_fact_flight_fits_seats"
        ),
        sa.CheckConstraint(
            "dep_airport_key <> arr_airport_key", name="ck_fact_flight_two_airports"
        ),
    )
    op.create_index("ix_fact_flight_date", "fact_flight", ["flight_date"])
    op.create_index(
        "ix_fact_flight_route_date",
        "fact_flight",
        ["dep_airport_key", "arr_airport_key", "flight_date"],
    )
    op.create_index(
        "ix_fact_flight_carrier_no_date",
        "fact_flight",
        ["carrier_code", "flight_no", "flight_date"],
    )
    op.create_index("ix_fact_flight_route_month", "fact_flight", ["route_month_id"])


def downgrade() -> None:
    op.drop_table("fact_flight")  # indexes are dropped with the table
