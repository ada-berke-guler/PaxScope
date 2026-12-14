# Run from the repo root with the virtual environment activated.
# On Windows, install make once with:  winget install ezwinports.make

.PHONY: help install up down db-shell migrate downgrade db-reset load-dims load-eurostat test

help:
	@echo "make install    install Python dependencies (incl. dev)"
	@echo "make up         start PostgreSQL in Docker"
	@echo "make down       stop containers (data is kept)"
	@echo "make migrate    apply all migrations"
	@echo "make downgrade  roll back the last migration"
	@echo "make db-shell   open psql inside the container"
	@echo "make db-reset   delete the database volume and migrate from scratch"
	@echo "make load-dims  load dimension tables (airports, dates, aircraft, carriers, sources)"
	@echo "make load-eurostat  load Eurostat monthly route data (period in config/scope.yaml)"
	@echo "make test       run Python tests"

install:
	python -m pip install -r requirements-dev.txt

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

test:
	python -m pytest
