# PaxScope

**Airline passenger figures and load factor platform**, built on open data and calibrated synthetic flight data.

> Inspired by the problem space I worked on during my airline internship. Built independently with open and synthetic data.

> **Status:** work in progress. See the roadmap below.

## What it does

- **Data layer:** a Python ETL pulls real monthly route data (Eurostat, DHMİ, OurAirports) into PostgreSQL, then generates **synthetic flight-level data** whose totals match the official monthly figures exactly.
- **App layer:** FastAPI + React / TypeScript. Flight-level passenger table, ±7 day date window, single-flight and similar-flight search, sorting and filters.
- **BI layer:** a Power BI report on the same database: load factor, seasonality, source markets.

## What is real and what is synthetic

| Data | Real or synthetic |
|---|---|
| Monthly passengers, seats and flights per route | **Real** (Eurostat) |
| Monthly airport traffic | **Real** (Eurostat, DHMİ) |
| Airports (IATA, ICAO, city, coordinates) | **Real** (OurAirports) |
| Individual flights, flight numbers, passenger mix | **Synthetic**, generated with a fixed seed and calibrated so flights add up to the real monthly totals |
| Airlines | **Fictional** brands and codes |

Every synthetic row is flagged with `is_synthetic = true`.

### How the synthetic flights are made

For each route and month, the generator takes Eurostat's real totals (passengers, seats, flights) and creates exactly that many flights:

- **Schedule:** a weekly program (busier at weekends) with flight numbers that repeat every week. Outbound numbers are even, return flights odd.
- **Aircraft:** a mix of the two aircraft sizes around Eurostat's average seats per flight.
- **Passengers:** the monthly total is split over the flights by spreading the month's empty seats at random. Adults, children and infants follow `config/pax_mix.yaml`, with more children during school holidays.
- **Calibration:** for every route-month, the flights add up **exactly** to Eurostat's passenger and flight counts. The load fails if they do not, and `make check-calibration` / `etl/tests/test_calibration_db.py` verify it in the database.
- **Reproducible:** a fixed seed gives bit-for-bit the same data on every run.

**Scope:** routes from Germany, the Netherlands and Belgium to Antalya (AYT), both directions, January 2022 to December 2024 (the latest month Eurostat publishes for these routes). See [docs/data_coverage.md](docs/data_coverage.md) for the loaded routes and quality check results.

## Tech stack

Python 3.12 · pandas · SQLAlchemy · PostgreSQL 16 · Alembic · FastAPI · React 19 · TypeScript · Vite · TanStack Query / Table · Mantine · Power BI · Docker · GitHub Actions

## Repository layout

```
etl/      extractors, transforms, synthetic flight generator, tests
api/      FastAPI app and tests
web/      React + TypeScript (Vite)
bi/       Power BI report and notes
db/       Alembic migrations
config/   configuration (e.g. passenger mix)
docs/     data dictionary, architecture
```

## Getting started

Requirements: Docker Desktop, Python 3.12+, Node.js 22.12+, GNU Make (Windows: `winget install ezwinports.make`).

```bash
cp .env.example .env            # then change the password (and POSTGRES_PORT if 5432 is taken)
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\Activate.ps1
make install                    # Python and web dependencies

make up                         # start PostgreSQL
make load-all                   # create tables, load all data, generate flights (~1 min)
make api                        # API on http://localhost:8000, docs at /docs
make web                        # in a second terminal: web app on http://localhost:5173
make test                       # run tests (API tests use a separate paxscope_test database)
make lint                       # ruff + black, same checks as CI

# or step by step: make migrate, load-dims, load-eurostat, generate, check-calibration
```

## Data sources

| Source | Content | License |
|---|---|---|
| [Eurostat](https://ec.europa.eu/eurostat) (`avia_par_*`, `avia_paoa`) | Monthly route and airport air passenger transport | Reuse allowed with attribution ([Eurostat copyright notice](https://ec.europa.eu/eurostat/about-us/policies/copyright)) |
| [DHMİ](https://www.dhmi.gov.tr) | Monthly Turkish airport traffic statistics | Terms under review; raw files are not stored in this repo |
| [OurAirports](https://ourairports.com/data/) | Airport reference data | Public domain |

The MIT license covers the code in this repository only, not the data.

## Roadmap

- [x] Project structure
- [x] Database and dimension tables
- [x] ETL: OurAirports, Eurostat
- [x] Synthetic flight generator with calibration test
- [ ] ETL: DHMİ (moved to v1.1)
- [x] REST API: health, meta, airport search, flight list and detail
- [x] REST API: filters, ±N day window, sorting, summary, similar flights
- [x] API tests and CI
- [x] React frontend: flight table with sorting and paging
- [x] React frontend: filters, shareable URLs, summary cards, load factor colors
- [x] React frontend: similar flights, CSV export, tests
- [ ] Deployment and live demo
- [ ] Power BI report

## License

[MIT](LICENSE) © 2026 Ada Berke Güler
