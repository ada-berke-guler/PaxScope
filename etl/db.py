"""Database helpers: engine, idempotent upsert, DataFrame conversion."""

from collections.abc import Iterable, Sequence
from functools import lru_cache
from typing import Any

import pandas as pd
from sqlalchemy import Connection, Engine, MetaData, Table, create_engine
from sqlalchemy.dialects.postgresql import insert

from etl.settings import database_url

BATCH_SIZE = 1000


@lru_cache
def get_engine() -> Engine:
    return create_engine(database_url(), pool_pre_ping=True)


def reflect_table(conn: Connection, name: str) -> Table:
    """Read the table definition from the database (Alembic owns the schema)."""
    return Table(name, MetaData(), autoload_with=conn)


def to_records(df: pd.DataFrame) -> list[dict[str, Any]]:
    """DataFrame -> list of dicts, with NaN / NA turned into None (SQL NULL)."""
    return df.astype(object).where(df.notna(), None).to_dict("records")


def upsert(
    conn: Connection,
    table_name: str,
    rows: Iterable[dict[str, Any]],
    conflict_cols: Sequence[str],
) -> int:
    """INSERT ... ON CONFLICT DO UPDATE. Running it twice gives the same result (E2)."""
    rows = list(rows)
    if not rows:
        return 0

    table = reflect_table(conn, table_name)
    update_cols = [c for c in rows[0] if c not in conflict_cols]

    for start in range(0, len(rows), BATCH_SIZE):
        stmt = insert(table).values(rows[start : start + BATCH_SIZE])
        stmt = stmt.on_conflict_do_update(
            index_elements=list(conflict_cols),
            set_={c: stmt.excluded[c] for c in update_cols},
        )
        conn.execute(stmt)
    return len(rows)
