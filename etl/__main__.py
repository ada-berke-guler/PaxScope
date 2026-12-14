"""Command line entry point.

    python -m etl load-dims                 # all dimension tables
    python -m etl load-dims --only airports # one or more, comma separated
    python -m etl load-dims --refresh       # download source files again
"""

import argparse
import logging
import sys
import time
from collections.abc import Callable

from sqlalchemy import Connection

from etl.db import get_engine
from etl.dimensions import airports, dates, static

log = logging.getLogger("etl")

Loader = Callable[[Connection, bool], int]

DIMENSION_LOADERS: dict[str, tuple[str, Loader]] = {
    "dates": ("dim_date", dates.load),
    "aircraft": ("dim_aircraft", static.load_aircraft),
    "carriers": ("dim_carrier", static.load_carriers),
    "sources": ("dim_source", static.load_sources),
    "airports": ("dim_airport", airports.load),
}


def run_loaders(loaders: dict[str, tuple[str, Loader]], refresh: bool) -> int:
    """Run each loader in its own transaction. A failing loader does not stop
    the others (E6). Returns the number of failures."""
    engine = get_engine()
    failures = 0
    for key, (table, loader) in loaders.items():
        started = time.perf_counter()
        try:
            with engine.begin() as conn:  # commit on success, rollback on error
                count = loader(conn, refresh)
            log.info("%-13s %6d rows  (%.1fs)", table, count, time.perf_counter() - started)
        except Exception:
            failures += 1
            log.exception("%s failed", table)
    return failures


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m etl")
    sub = parser.add_subparsers(dest="command", required=True)

    dims = sub.add_parser("load-dims", help="load dimension tables")
    dims.add_argument("--only", help=f"comma separated: {','.join(DIMENSION_LOADERS)}")
    dims.add_argument("--refresh", action="store_true", help="download source files again")

    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)-5s %(message)s")

    if args.command == "load-dims":
        selected = DIMENSION_LOADERS
        if args.only:
            names = [n.strip() for n in args.only.split(",")]
            unknown = set(names) - DIMENSION_LOADERS.keys()
            if unknown:
                parser.error(f"unknown loader(s): {', '.join(sorted(unknown))}")
            selected = {n: DIMENSION_LOADERS[n] for n in names}
        return 1 if run_loaders(selected, args.refresh) else 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
