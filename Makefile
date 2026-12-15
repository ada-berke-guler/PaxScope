# Run from the repo root with the virtual environment activated.
# On Windows, install make once with:  winget install ezwinports.make

.PHONY: help install up down db-shell migrate downgrade db-reset load-dims load-eurostat generate check-calibration load-all api web gen-api test lint format

help:
	@echo "make install    install Python (incl. dev) and web dependencies"
	@echo "make up         start PostgreSQL in Docker"
	@echo "make down       stop containers (data is kept)"
	@echo "make migrate    apply all migrations"
	@echo "make downgrade  roll back the last migration"
	@echo "make db-shell   open psql inside the container"
	@echo "make db-reset   delete the database volume and migrate from scratch"
	@echo "make load-dims  load dimension tables (airports, dates, aircraft, carriers, sources)"
	@echo "make load-eurostat  load Eurostat monthly route data (period in config/scope.yaml)"
	@echo "make generate   generate synthetic flights (fact_flight)"
	@echo "make check-calibration  verify flights add up to Eurostat totals"
	@echo "make load-all   migrate + everything above, in order"
	@echo "make api        run the API on http://localhost:8000 (docs at /docs)"
	@echo "make web        run the web app on http://localhost:5173 (needs the API)"
	@echo "make gen-api    regenerate the TypeScript API types (needs the API)"
	@echo "make test       run Python and web tests"
	@echo "make lint       check code style (ruff, black), same as CI"
	@echo "make format     fix code style"

install:
	python -m pip install -r requirements-dev.txt
	cd web && npm ci

up:
	docker compose up -d --wait

down:
	docker compose down

migrate:
	alembic -c db/alembic.ini upgrade head

downgrade:
	alembic -c db/alembic.ini downgrade -1

db-shell:
	docker compose exec db sh -c 'psql -U "$$POSTGRES_USER" -d "$$POSTGRES_DB"'

db-reset:
	docker compose down -v
	docker compose up -d --wait
	alembic -c db/alembic.ini upgrade head

load-dims:
	python -m etl load-dims

load-eurostat:
	python -m etl load-eurostat

generate:
	python -m etl generate

check-calibration:
	python -m etl check-calibration

load-all: migrate
	python -m etl load-all

api:
	uvicorn api.main:app --reload --port 8000

web:
	cd web && npm run dev

gen-api:
	cd web && npm run gen:api

test:
	python -m pytest
	cd web && npm test

lint:
	python -m ruff check .
	python -m black --check .
	cd web && npm run lint && npm run format:check

format:
	python -m ruff check --fix .
	python -m black .
	cd web && npm run format
