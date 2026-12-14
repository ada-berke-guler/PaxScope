"""FastAPI application.

Run locally:  uvicorn api.main:app --reload --port 8000
Docs:         http://localhost:8000/docs
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routers import airports, flights, health, meta
from api.settings import get_settings

app = FastAPI(
    title="PaxScope API",
    version="0.1.0",
    description=(
        "Airline passenger figures on open data. Monthly route totals are real "
        "(Eurostat); flight-level data is simulated and calibrated to those totals."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origin_list,
    allow_methods=["GET"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(meta.router)
app.include_router(airports.router)
app.include_router(flights.router)
