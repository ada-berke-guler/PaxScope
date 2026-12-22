# PaxScope

[![CI](https://github.com/ada-berke-guler/PaxScope/actions/workflows/ci.yml/badge.svg)](https://github.com/ada-berke-guler/PaxScope/actions/workflows/ci.yml)

**Airline passenger figures and load factor platform**, built on open data and calibrated synthetic flight data.

**Live demo: [paxscopee.vercel.app](https://paxscopee.vercel.app)** · [API docs](https://paxscopee.vercel.app/api/docs) · [example search: Düsseldorf departures, 16 July 2023 ±7 days](https://paxscopee.vercel.app/?date=2023-07-16&window_days=7&dep=DUS)

Nothing to install: click a flight number to compare the flight with similar ones, or export any search as CSV. The free database sleeps when nobody uses it, so the first load can take a little longer.

![Searching Düsseldorf to Antalya and comparing a flight with similar ones](docs/images/demo.gif)

> Inspired by the problem space I worked on during my airline internship. Built independently with open and synthetic data.

## What it does

- **Data layer:** a Python ETL pulls real monthly route data (Eurostat) and airports (OurAirports) into PostgreSQL, then generates **synthetic flight-level data** whose totals match the official monthly figures exactly.
- **App layer:** FastAPI + React / TypeScript. Flight-level passenger table, ±7 day date window, single-flight and similar-flight search, sorting, filters and CSV export.
- **BI layer:** a [Power BI report](bi/README.md) on load factor, seasonality and source markets, with tested reporting views behind it. It is saved as text files, so every change shows up in Git.

![Power BI report: overview page](docs/images/bi-overview.png)

More in the docs: [architecture and decisions](docs/architecture.md) · [data dictionary](docs/data_dictionary.md) · [data coverage](docs/data_coverage.md)

## What is real and what is synthetic

| Data | Real or synthetic |
|---|---|
| Monthly passengers, seats and flights per route | **Real** (Eurostat) |
| Airports (IATA, ICAO, city, coordinates) | **Real** (OurAirports) |
| Individual flights, flight numbers, passenger mix | **Synthetic**, generated with a fixed seed and calibrated so flights add up to the real monthly totals |
| Airlines | **Fictional** brands and codes |

Every synthetic row is flagged with `is_synthetic = true`.

### How the synthetic flights are made

For each route and month, the generator takes Eurostat's real totals (passengers, seats, flights) and creates exactly that many flights:

- **Schedule:** more flights at weekends. The first flight of the day on a route always has the same number, so does the second, and so on. Numbers to Antalya are even, back odd.
- **Aircraft:** a mix of the two aircraft sizes around Eurostat's average seats per flight.
- **Passengers:** the monthly total is split over the flights by spreading the month's empty seats at random. Adults, children and infants follow `config/pax_mix.yaml`, with more children during school holidays.
- **Calibration:** for every route-month, the flights add up **exactly** to Eurostat's passenger and flight counts. The load fails if they do not, and `python -m etl check-calibration` verifies it in the database.
- **Reproducible:** a fixed seed gives bit-for-bit the same data on every run.

**Scope:** routes from Germany, the Netherlands and Belgium to Antalya (AYT), both directions, January 2022 to December 2024 (the latest month Eurostat publishes for these routes). See [docs/data_coverage.md](docs/data_coverage.md) for the loaded routes and quality check results.

## Tech stack

Python 3.12 · pandas · SQLAlchemy · PostgreSQL 16 · Alembic · FastAPI · React 19 · TypeScript · Vite · TanStack Query / Table · Mantine · Power BI · Docker · GitHub Actions · Vercel · Neon

## Repository layout

```
etl/      extractors, transforms, synthetic flight generator, tests
api/      FastAPI app and tests
web/      React + TypeScript (Vite)
bi/       Power BI report as a project (pages, data model, measures)
db/       Alembic migrations
config/   scope, aircraft, fictional airlines, passenger mix
docs/     architecture, data dictionary, data coverage
```

## Run it locally

You only need this to change the code, the [live demo](https://paxscopee.vercel.app) shows everything else.

Requirements: [Docker](https://www.docker.com/products/docker-desktop/) (running), [Python](https://www.python.org/downloads/) 3.12+, [Node.js](https://nodejs.org) 22.12+.

**1. Get the code and create a virtual environment**

```bash
git clone https://github.com/ada-berke-guler/PaxScope.git
cd PaxScope
python -m venv .venv
```

| | Windows (PowerShell) | macOS / Linux |
|---|---|---|
| Activate it | `.venv\Scripts\Activate.ps1` | `source .venv/bin/activate` |
| Create the settings file | `Copy-Item .env.example .env` | `cp .env.example .env` |

The values in `.env` work as they are. If port 5432 is already in use, change it in both `POSTGRES_PORT` and `DATABASE_URL`.

**2. Install, start the database and load the data** (the download and load take about a minute)

```bash
python -m pip install -r requirements-dev.txt
docker compose up -d --wait
python -m alembic -c db/alembic.ini upgrade head
python -m etl load-all
```

**3. Start the API and the web app** in two terminals

```bash
python -m uvicorn api.main:app --port 8000      # terminal 1, with .venv active. Docs: http://localhost:8000/docs
```

```bash
cd web                                          # terminal 2
npm ci
npm run dev                                     # http://localhost:5173
```

**Tests:** `python -m pytest` (uses a separate `paxscope_test` database) and `npm test` in `web/`.

With GNU Make there are shortcuts for all of this, see `make help`.

## Deployment

One Vercel project serves both parts from the same domain: the web app at `/` and the API at `/api` ([vercel.json](vercel.json), [api/vercel.py](api/vercel.py)). The database is PostgreSQL on Neon, in the same region (Frankfurt). Every push to `main` is deployed. The only setting is `DATABASE_URL`.

## Data sources

| Source | Content | License |
|---|---|---|
| [Eurostat](https://ec.europa.eu/eurostat) (`avia_par_de`, `avia_par_nl`, `avia_par_be`) | Monthly passengers, seats and flights per route | Reuse allowed with attribution ([Eurostat copyright notice](https://ec.europa.eu/eurostat/about-us/policies/copyright)) |
| [OurAirports](https://ourairports.com/data/) | Airport reference data | Public domain |

The MIT license covers the code in this repository only, not the data.

## Roadmap

**v1.0:** data pipeline, synthetic flight generator, REST API, web app, tests, CI and live demo.

**v1.1, done so far:** Power BI report.

**Planned for v1.1:**

- [ ] Monthly airport totals from DHMİ, the Turkish airport authority, once the terms of use are clear

## License

[MIT](LICENSE) © 2026 Ada Berke Güler
