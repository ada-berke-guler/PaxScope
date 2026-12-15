"""Small, deterministic data set for the endpoint tests.

Flights are plain dicts that look like the API response. The tests compute the expected
answer from them in Python, so the SQL is checked against a second implementation.
"""

import datetime as dt
import random

AIRPORTS = [
    # iata, icao, name, city, country_code, country_name
    ("AYT", "LTAI", "Antalya International Airport", "Antalya", "TR", "Türkiye"),
    ("AMS", "EHAM", "Amsterdam Airport Schiphol", "Amsterdam", "NL", "Netherlands"),
    ("BRU", "EBBR", "Brussels Airport", "Brussels", "BE", "Belgium"),
    ("DUS", "EDDL", "Düsseldorf Airport", "Düsseldorf", "DE", "Germany"),
    ("DTM", "EDLW", "Dortmund Airport", "Dortmund", "DE", "Germany"),
    # No flights: must not show up in /meta or in the default airport search.
    ("DUB", "EIDW", "Dublin Airport", "Dublin", "IE", "Ireland"),
]
CARRIERS = [("AR7", "Aurelia Air"), ("MR7", "Meridia Air"), ("SV7", "Sunvale Airways")]
AIRCRAFT = [("738", "Boeing 737-800", 189), ("320", "Airbus A320", 180), ("319", "A319", 150)]

# Stored in an order that differs from code order, so sorting by key would be noticed.
ROUTES = [("DUS", "AYT"), ("AMS", "AYT"), ("DTM", "AYT"), ("BRU", "AYT")]
ROUTES += [(arr, dep) for dep, arr in ROUTES]

FIRST_DAY = dt.date(2023, 2, 1)
DAYS = 28


def build_flights() -> list[dict]:
    rng = random.Random(7)
    flights = []
    for day in range(DAYS):
        for route_no, (dep, arr) in enumerate(ROUTES):
            for slot in range(2):
                type_code, _, seats = rng.choice(AIRCRAFT)
                # Every third flight has a round load factor, so limits such as
                # min_lf=0.9 hit exact matches. Coarse numbers also create many ties.
                share = rng.choice([0.5, 0.9, 1.0]) if rng.random() < 1 / 3 else rng.random()
                seated = int(seats * share)
                child = seated // 10
                male = (seated - child) // 2
                infant = rng.randint(0, 3)
                flights.append(
                    {
                        "id": len(flights) + 1,
                        "carrier": CARRIERS[(route_no + slot) % 3][0],
                        "flight_no": str(1000 + 10 * route_no + slot),
                        "dep": dep,
                        "arr": arr,
                        "date": (FIRST_DAY + dt.timedelta(days=day)).isoformat(),
                        "aircraft": type_code,
                        "seats": seats,
                        "male": male,
                        "female": seated - child - male,
                        "child": child,
                        "infant": infant,
                        "total": seated + infant,
                        "load_factor": seated / seats,
                        "is_synthetic": True,
                    }
                )
    # Insertion order must not look like any sort order.
    rng.shuffle(flights)
    return flights


FLIGHTS = build_flights()


def expected_summary(flights: list[dict]) -> dict:
    if not flights:
        return {
            "total_flights": 0,
            "total_passengers": 0,
            "avg_passengers": None,
            "load_factor": None,
            "child_infant_ratio": None,
        }
    total = sum(x["total"] for x in flights)
    return {
        "total_flights": len(flights),
        "total_passengers": total,
        "avg_passengers": total / len(flights),
        "load_factor": sum(x["total"] - x["infant"] for x in flights)
        / sum(x["seats"] for x in flights),
        "child_infant_ratio": sum(x["child"] + x["infant"] for x in flights) / total,
    }
