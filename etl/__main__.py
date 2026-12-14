"""Command line entry point.

    python -m etl load-dims                     # all dimension tables
    python -m etl load-dims --only airports     # one or more, comma separated
    python -m etl load-eurostat                 # period from config/scope.yaml
    python -m etl load-eurostat --from 2023-01 --to 2024-12
    add --refresh to download source files again
"""

import argparse
import logging
import re
import sys
import time
from collections.abc import Callable

from sqlalchemy import Connection, text

from etl import report
from etl.db import get_engine
from etl.dimensions import airports, dates, static
from etl.runlog import run_log
from etl.settings import REPO_ROOT, load_config
from etl.sources import eurostat

log = logging.getLogger("etl")

Loader = Callable[[Connection, bool], int]

DIMENSION_LOADERS: dict[str, tuple[str, Loader]] = {
    "dates": ("dim_date", dates.load),
    "aircraft": ("dim_aircraft", static.load_aircraft),
    "carriers": ("dim_carrier", static.load_carriers),
    "sources": ("dim_source", static.load_sources),
    "airports": ("dim_airport", airports.load),
}

COVERAGE_REPORT = REPO_ROOT / "docs" / "data_coverage.md"


def load_dims(names: list[str], refresh: bool) -> int:
    """Each loader runs in its own transaction and has its own log row.
    A failing loader does not stop the others (E6). Returns the number of failures."""
    failures = 0
    for name in names:
        table, loader = DIMENSION_LOADERS[name]
        started = time.perf_counter()
        try:
            with run_log(table, {"refresh": refresh}) as stats, get_engine().begin() as conn:
                stats.rows_loaded = loader(conn, refresh)
            log.info("%-13s %6d rows  (%.1fs)", table, stats.rows_loaded, time.perf_counter() - started)
        except Exception:
            failures += 1
            log.exception("%s failed", table)
    return failures


def load_eurostat(start: str, end: str, refresh: bool) -> int:
    scope = load_config("scope")["eurostat"]
    countries = scope["countries"]
    partners = set(scope["partner_airports"])
    params = {"from": start, "to": end, "countries": countries, "partners": sorted(partners)}
    try:
        with run_log("eurostat", params) as stats, get_engine().begin() as conn:
            result = eurostat.run(conn, countries, partners, start, end, refresh)
            stats.rows_extracted = result.rows_extracted
            stats.rows_loaded = result.rows_loaded
            stats.error_count = sum(i.severity == "error" for i in result.issues)
            stats.warning_count = sum(i.severity == "warning" for i in result.issues)
            iata = dict(conn.execute(text("SELECT icao_code, iata_code FROM dim_airport")).all())
    except Exception:
        log.exception("eurostat failed")
        return 1

    for issue in result.issues:
        log.log(logging.ERROR if issue.severity == "error" else logging.WARNING, "%s", issue)
    report.write(
        COVERAGE_REPORT, report.coverage_markdown(result.routes, result.issues, iata, start, end)
    )
    log.info(
        "fact_route_month %d rows loaded, %d errors, %d warnings. Report: %s",
        stats.rows_loaded,
        stats.error_count,
        stats.warning_count,
        COVERAGE_REPORT.relative_to(REPO_ROOT),
    )
    return 0


def year_month(value: str) -> str:
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", value):
        raise argparse.ArgumentTypeError(f"expected YYYY-MM, got {value!r}")
    return value


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m etl")
    sub = parser.add_subparsers(dest="command", required=True)

    dims = sub.add_parser("load-dims", help="load dimension tables")
    dims.add_argument("--only", help=f"comma separated: {','.join(DIMENSION_LOADERS)}")
    dims.add_argument("--refresh", action="store_true", help="download source files again")

    period = load_config("scope")["eurostat"]["period"]
    euro = sub.add_parser("load-eurostat", help="load monthly route data into fact_route_month")
    euro.add_argument("--from", dest="start", type=year_month, default=period["from"])
    euro.add_argument("--to", dest="end", type=year_month, default=period["to"])
    euro.add_argument("--refresh", action="store_true", help="download source files again")

    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)-5s %(message)s")

    if args.command == "load-dims":
        names = list(DIMENSION_LOADERS)
        if args.only:
            names = [n.strip() for n in args.only.split(",")]
            unknown = set(names) - DIMENSION_LOADERS.keys()
            if unknown:
                parser.error(f"unknown loader(s): {', '.join(sorted(unknown))}")
        return 1 if load_dims(names, args.refresh) else 0

    if args.command == "load-eurostat":
        if args.start > args.end:
            parser.error("--from must not be after --to")
        return load_eurostat(args.start, args.end, args.refresh)

    return 0


if __name__ == "__main__":
    sys.exit(main())
