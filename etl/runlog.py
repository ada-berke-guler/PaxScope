"""etl_run_log: one row per ETL step (E5).

The log row is written in its own transaction, so it survives even when the
step itself fails and its data transaction is rolled back.
"""

import json
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any

from sqlalchemy import text

from etl.db import get_engine


@dataclass
class RunStats:
    rows_extracted: int | None = None
    rows_loaded: int | None = None
    error_count: int = 0
    warning_count: int = 0
    message: str | None = None


def _finish(run_id: int, status: str, stats: RunStats) -> None:
    with get_engine().begin() as conn:
        conn.execute(
            text(
                """
                UPDATE etl_run_log
                SET finished_at = now(), status = :status,
                    rows_extracted = :rows_extracted, rows_loaded = :rows_loaded,
                    error_count = :error_count, warning_count = :warning_count,
                    message = :message
                WHERE run_id = :run_id
                """
            ),
            {"run_id": run_id, "status": status, **stats.__dict__},
        )


@contextmanager
def run_log(source: str, params: dict[str, Any] | None = None) -> Iterator[RunStats]:
    """Usage:
    with run_log("eurostat", {"from": "2022-01"}) as stats:
        stats.rows_loaded = ...
    """
    with get_engine().begin() as conn:
        run_id = conn.execute(
            text(
                "INSERT INTO etl_run_log (source, params, status) "
                "VALUES (:source, CAST(:params AS jsonb), 'running') RETURNING run_id"
            ),
            {"source": source, "params": json.dumps(params) if params else None},
        ).scalar_one()

    stats = RunStats()
    try:
        yield stats
    except Exception as exc:
        stats.error_count += 1
        stats.message = f"{type(exc).__name__}: {exc}"[:2000]
        _finish(run_id, "failed", stats)
        raise
    _finish(run_id, "success", stats)
