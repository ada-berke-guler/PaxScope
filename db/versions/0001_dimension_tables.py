"""dimension tables

Revision ID: 0001
Revises:
Create Date: 2026-12-14
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # One row per calendar day. date_key is YYYYMMDD, e.g. 20260216.
    op.create_table(
        "dim_date",
        sa.Column("date_key", sa.Integer, primary_key=True, autoincrement=False),
        sa.Column("date", sa.Date, nullable=False, unique=True),
        sa.Column("year", sa.SmallInteger, nullable=False),
        sa.Column("quarter", sa.SmallInteger, nullable=False),
        sa.Column("month", sa.SmallInteger, nullable=False),
        sa.Column("month_name", sa.Text, nullable=False),
        sa.Column("day", sa.SmallInteger, nullable=False),
        sa.Column("iso_week", sa.SmallInteger, nullable=False),
        sa.Column("weekday", sa.SmallInteger, nullable=False),  # ISO: 1 = Monday
        sa.Column("weekday_name", sa.Text, nullable=False),
        sa.Column("is_weekend", sa.Boolean, nullable=False),
        sa.Column("season", sa.Text, nullable=False),  # IATA season: summer / winter
        sa.Column("is_school_holiday", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.CheckConstraint("quarter BETWEEN 1 AND 4", name="ck_dim_date_quarter"),
        sa.CheckConstraint("month BETWEEN 1 AND 12", name="ck_dim_date_month"),
        sa.CheckConstraint("weekday BETWEEN 1 AND 7", name="ck_dim_date_weekday"),
        sa.CheckConstraint("season IN ('summer', 'winter')", name="ck_dim_date_season"),
    )

    op.create_table(
        "dim_airport",
        sa.Column("airport_key", sa.Integer, sa.Identity(), primary_key=True),
        sa.Column("iata_code", sa.String(3), nullable=False, unique=True),
        sa.Column("icao_code", sa.String(4)),
        sa.Column("name", sa.Text, nullable=False),
        sa.Column("city", sa.Text),
        sa.Column("country_code", sa.String(2), nullable=False),
        sa.Column("country_name", sa.Text),
        sa.Column("latitude", sa.Numeric(9, 6)),
        sa.Column("longitude", sa.Numeric(9, 6)),
        sa.Column("airport_type", sa.Text),
    )
    # Autocomplete searches by city name (A7). Lower-case index for ILIKE prefix search.
    op.create_index("ix_dim_airport_city_lower", "dim_airport", [sa.text("lower(city)")])

    op.create_table(
        "dim_aircraft",
        sa.Column("aircraft_key", sa.Integer, sa.Identity(), primary_key=True),
        sa.Column("type_code", sa.String(4), nullable=False, unique=True),  # e.g. 738
        sa.Column("name", sa.Text, nullable=False),  # e.g. Boeing 737-800
        sa.Column("seats", sa.SmallInteger, nullable=False),
        sa.CheckConstraint("seats > 0", name="ck_dim_aircraft_seats_positive"),
    )

    op.create_table(
        "dim_carrier",
        sa.Column("carrier_key", sa.Integer, sa.Identity(), primary_key=True),
        sa.Column("carrier_code", sa.String(3), nullable=False, unique=True),
        sa.Column("name", sa.Text, nullable=False),
        sa.Column("is_fictional", sa.Boolean, nullable=False, server_default=sa.true()),
    )

    op.create_table(
        "dim_source",
        sa.Column("source_key", sa.Integer, sa.Identity(), primary_key=True),
        sa.Column("name", sa.Text, nullable=False, unique=True),
        sa.Column("url", sa.Text, nullable=False),
        sa.Column("license_note", sa.Text, nullable=False),
    )


def downgrade() -> None:
    op.drop_table("dim_source")
    op.drop_table("dim_carrier")
    op.drop_table("dim_aircraft")
    op.drop_index("ix_dim_airport_city_lower", table_name="dim_airport")
    op.drop_table("dim_airport")
    op.drop_table("dim_date")
