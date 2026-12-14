"""index for the default flight table sort

The flight table is sorted by (flight_date, carrier_code, flight_no) by default.
An index in that order lets PostgreSQL read rows already sorted instead of
sorting all 150,000 flights for every page. It also serves date filters,
because flight_date is its first column, so the old (flight_date) index goes.

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-14
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_index(
        "ix_fact_flight_date_carrier_no",
        "fact_flight",
        ["flight_date", "carrier_code", "flight_no"],
    )
    op.drop_index("ix_fact_flight_date", table_name="fact_flight")


def downgrade() -> None:
    op.create_index("ix_fact_flight_date", "fact_flight", ["flight_date"])
    op.drop_index("ix_fact_flight_date_carrier_no", table_name="fact_flight")
