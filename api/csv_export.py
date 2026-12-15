"""CSV export of flights, written in chunks so the whole result is never in memory."""

import csv
import io
from collections.abc import Iterator

from sqlalchemy import Connection, Select

CHUNK_ROWS = 2000
COLUMNS = (
    "carrier",
    "carrier_name",
    "flight_no",
    "dep",
    "arr",
    "date",
    "aircraft",
    "seats",
    "male",
    "female",
    "child",
    "infant",
    "total",
    "load_factor",
    "is_synthetic",
)
# Excel only reads a CSV file as UTF-8 when it starts with this mark.
BOM = "﻿"


def csv_chunks(conn: Connection, stmt: Select) -> Iterator[str]:
    """The header line, then up to CHUNK_ROWS flights at a time."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    buffer.write(BOM)
    writer.writerow(COLUMNS)

    # yield_per uses a server-side cursor: PostgreSQL keeps the result and sends it in parts.
    result = conn.execute(stmt, execution_options={"yield_per": CHUNK_ROWS})
    for rows in result.mappings().partitions():
        for row in rows:
            values = dict(row) | {"load_factor": round(row["load_factor"], 4)}
            writer.writerow([values[name] for name in COLUMNS])
        yield buffer.getvalue()
        buffer.seek(0)
        buffer.truncate()
    # Only non-empty when no flight matched: the file is then just the header.
    if buffer.tell():
        yield buffer.getvalue()
