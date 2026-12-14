"""Response models. They also define the OpenAPI schema the frontend types are generated from."""

from datetime import date

from pydantic import BaseModel, Field


class Health(BaseModel):
    status: str
    database: str


class Carrier(BaseModel):
    code: str
    name: str


class AircraftType(BaseModel):
    type_code: str
    name: str
    seats: int


class Airport(BaseModel):
    iata: str
    icao: str | None
    name: str
    city: str | None
    country_code: str
    country_name: str | None


class DateRange(BaseModel):
    min: date | None
    max: date | None


class Meta(BaseModel):
    carriers: list[Carrier]
    aircraft: list[AircraftType]
    airports: list[Airport] = Field(description="Airports that have flights")
    date_range: DateRange
    total_flights: int
    is_synthetic: bool = Field(description="Flight-level rows are simulated")
    notice: str


class Flight(BaseModel):
    id: int
    carrier: str
    carrier_name: str
    flight_no: str
    dep: str
    arr: str
    date: date
    aircraft: str
    seats: int
    male: int
    female: int
    child: int
    infant: int
    total: int
    load_factor: float = Field(
        description="(male + female + child) / seats. Infants have no seat and are excluded."
    )
    is_synthetic: bool


class FlightPage(BaseModel):
    items: list[Flight]
    total: int = Field(description="Number of flights matching the filters")
    page: int
    page_size: int
