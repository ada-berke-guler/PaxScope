"""fact_route_month and etl_run_log

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-14
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Real monthly totals per directed route (e.g. DUS -> AYT), from Eurostat.
    op.create_table(
        "fact_route_month",
        sa.Column("route_month_id", sa.BigInteger, sa.Identity(), primary_key=True),
        sa.Column(
            "dep_airport_key", sa.Integer, sa.ForeignKey("dim_airport.airport_key"), nullable=False
        ),
        sa.Column(
            "arr_airport_key", sa.Integer, sa.ForeignKey("dim_airport.airport_key"), nullable=False
        ),
        sa.Column("month_start", sa.Date, nullable=False),  # first day of the month
        sa.Column("passengers_carried", sa.Integer),
        sa.Column("passengers_on_board", sa.Integer),
        sa.Column("seats", sa.Integer),
        sa.Column("flights", sa.Integer),
        sa.Column("eurostat_route", sa.Text, nullable=False),  # e.g. DE_EDDL_TR_LTAI
        sa.Column("source_key", sa.Integer, sa.ForeignKey("dim_source.source_key"), nullable=False),
        sa.Column(
            "loaded_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.UniqueConstraint(
            "dep_airport_key", "arr_airport_key", "month_start", name="uq_fact_route_month"
        ),
        sa.CheckConstraint(
            "date_trunc('month', month_start) = month_start", name="ck_route_month_first_day"
        ),
        sa.CheckConstraint(
            "passengers_carried >= 0 AND passengers_on_board >= 0 AND seats >= 0 AND flights >= 0",
            name="ck_route_month_non_negative",
        ),
        sa.CheckConstraint(
            "dep_airport_key <> arr_airport_key", name="ck_route_month_two_airports"
        ),
    )

    op.create_table(
        "etl_run_log",
        sa.Column("run_id", sa.BigInteger, sa.Identity(), primary_key=True),
        sa.Column("source", sa.Text, nullable=False),
        sa.Column("params", JSONB),
        sa.Column(
            "started_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column("finished_at", sa.DateTime(timezone=True)),
        sa.Column("status", sa.Text, nullable=False),
        sa.Column("rows_extracted", sa.Integer),
        sa.Column("rows_loaded", sa.Integer),
        sa.Column("error_count", sa.Integer, nullable=False, server_default="0"),
        sa.Column("warning_count", sa.Integer, nullable=False, server_default="0"),
        sa.Column("message", sa.Text),
        sa.CheckConstraint(
            "status IN ('running', 'success', 'failed')", name="ck_etl_run_log_status"
        ),
    )
    op.create_index("ix_etl_run_log_source_started", "etl_run_log", ["source", "started_at"])


def downgrade() -> None:
    op.drop_index("ix_etl_run_log_source_started", table_name="etl_run_log")
    op.drop_table("etl_run_log")
    op.drop_table("fact_route_month")
