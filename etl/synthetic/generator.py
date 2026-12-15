"""Pure generator: monthly route totals in, individual flights out. No database here.

For one directed route and month (e.g. DUS -> AYT, July 2023: 474 flights,
95,602 passengers on board, 101,452 seats) it produces 474 flights so that:

  * the flights spread over the month in a weekly program (weekends busier),
  * each flight has an aircraft whose seat counts add up close to Eurostat's seats,
  * passengers add up EXACTLY to Eurostat's monthly total (calibration, H2/E8),
  * nobody except infants sits without a seat on any flight,
  * the same seed always gives the same result.
"""

import calendar
import hashlib
from dataclasses import dataclass
from datetime import date
from functools import cache
from typing import Any

import numpy as np
import pandas as pd

from etl.dimensions.dates import is_school_holiday

FLIGHT_NO_BASE = 1000
FLIGHT_NOS_PER_ROUTE = 100  # 50 daily slots x 2 directions
MAX_SLOTS = FLIGHT_NOS_PER_ROUTE // 2


@dataclass(frozen=True)
class Aircraft:
    type_code: str
    seats: int


@dataclass(frozen=True)
class Carrier:
    code: str
    share: float


@dataclass(frozen=True)
class MixConfig:
    seed: int
    infant_rate: dict[str, float]
    child_rate: dict[str, float]
    female_share_of_adults: float
    market_family_factor: dict[str, float]
    weekday_weights: dict[int, float]
    empty_seat_noise_sigma: float
    max_infant_share_of_seats: float
    default_seats_per_flight: int

    @classmethod
    def from_dict(cls, d: dict[str, Any], seed: int | None = None) -> "MixConfig":
        return cls(
            seed=int(seed if seed is not None else d["seed"]),
            infant_rate=d["infant_rate"],
            child_rate=d["child_rate"],
            female_share_of_adults=float(d["female_share_of_adults"]),
            market_family_factor=d["market_family_factor"],
            weekday_weights={int(k): float(v) for k, v in d["weekday_weights"].items()},
            empty_seat_noise_sigma=float(d["empty_seat_noise_sigma"]),
            max_infant_share_of_seats=float(d["max_infant_share_of_seats"]),
            default_seats_per_flight=int(d["default_seats_per_flight"]),
        )


class CalibrationError(RuntimeError):
    pass


# ---------- building blocks ----------


def rng_for(seed: int, *parts: object) -> np.random.Generator:
    """A random generator that depends only on the seed and the given parts.

    Each route-month gets its own generator, so the result for DUS -> AYT in
    July 2023 does not change when another route is added or the order changes.
    """
    digest = hashlib.sha256("|".join(map(str, (seed, *parts))).encode()).digest()
    return np.random.default_rng(int.from_bytes(digest[:8], "little"))


def allocate(total: int, weights: np.ndarray, caps: np.ndarray) -> np.ndarray:
    """Split the integer `total` over items in proportion to `weights`, never
    giving an item more than its cap. The result always sums to exactly `total`.

    1. proportional shares; items that would pass their cap get the cap and
       the rest is shared again among the others (repeat),
    2. round down, then give the leftover units to the largest remainders.
    """
    caps = np.asarray(caps, dtype=np.int64)
    weights = np.maximum(np.asarray(weights, dtype=float), 1e-12)
    if total < 0 or total > caps.sum():
        raise CalibrationError(f"cannot allocate {total} within caps summing to {caps.sum()}")

    alloc = np.zeros(len(caps))
    free = caps > 0
    while free.any():
        remaining = total - alloc.sum()
        share = np.zeros(len(caps))
        share[free] = remaining * weights[free] / weights[free].sum()
        over = free & (share >= caps)
        if not over.any():
            alloc[free] = share[free]
            break
        alloc[over] = caps[over]
        free &= ~over

    out = np.minimum(np.floor(alloc).astype(np.int64), caps)
    left = int(total - out.sum())
    if left > 0:
        frac = alloc - out
        frac[out >= caps] = -1.0
        out[np.argsort(-frac, kind="stable")[:left]] += 1
    return out


def daily_counts(
    n: int, year: int, month: int, weekday_weights: dict[int, float], rng: np.random.Generator
) -> tuple[list[date], np.ndarray]:
    """Spread n flights over the days of a month.

    Every Saturday gets the same base number of flights (a weekly program);
    the few left over are added as extra flights on random days.
    """
    days = [date(year, month, d) for d in range(1, calendar.monthrange(year, month)[1] + 1)]
    w = np.array([weekday_weights[d.isoweekday()] for d in days])
    ideal = n * w / w.sum()
    counts = np.floor(ideal).astype(np.int64)  # plain floor: remainders are never negative
    extra = n - int(counts.sum())
    if extra > 0:
        frac = ideal - counts
        counts[rng.choice(len(days), size=extra, replace=False, p=frac / frac.sum())] += 1
    return days, counts


def seat_mix(n: int, avg_seats: float, levels: list[int], rng: np.random.Generator) -> np.ndarray:
    """Seats per flight using the two aircraft sizes around the average,
    mixed so the total is as close as possible to n * avg_seats."""
    if avg_seats <= levels[0]:
        return np.full(n, levels[0])
    if avg_seats >= levels[-1]:
        return np.full(n, levels[-1])
    lo = max(s for s in levels if s <= avg_seats)
    hi = min(s for s in levels if s >= avg_seats)
    seats = np.full(n, lo)
    if hi > lo:
        k = int(round(n * (avg_seats - lo) / (hi - lo)))
        seats[rng.choice(n, size=k, replace=False)] = hi
    return seats


def ensure_capacity(seats: np.ndarray, needed: int, levels: list[int]) -> np.ndarray:
    """Upgrade the smallest aircraft one size at a time until `needed` seats exist."""
    seats = seats.copy()
    while seats.sum() < needed:
        candidates = np.flatnonzero(seats < levels[-1])
        if len(candidates) == 0:
            break
        i = candidates[np.argmin(seats[candidates])]
        seats[i] = min(s for s in levels if s > seats[i])
    return seats


@cache
def _holiday(d: date) -> bool:
    return is_school_holiday(d)


# ---------- one route-month ----------


@dataclass(frozen=True)
class RouteMonth:
    route_month_id: int
    dep_iata: str
    arr_iata: str
    dep_airport_key: int
    arr_airport_key: int
    home_country: str  # country of the non-partner airport, e.g. DE
    outbound: bool  # home -> partner (e.g. DUS -> AYT)
    pair_index: int  # position of the airport pair, used for flight numbers
    month_start: date
    passengers: int
    seats: int | None
    flights: int


@cache
def carrier_for_slot(seed: int, pair: str, slot: int, carriers: tuple[Carrier, ...]) -> str:
    """The same daily slot on a route is always flown by the same airline,
    in both directions and in every month. Cached: only a few hundred slots exist."""
    rng = rng_for(seed, "carrier", pair, slot)
    shares = np.array([c.share for c in carriers])
    return carriers[rng.choice(len(carriers), p=shares / shares.sum())].code


def generate_route_month(
    rm: RouteMonth, aircraft: list[Aircraft], carriers: list[Carrier], cfg: MixConfig
) -> pd.DataFrame:
    n, total = rm.flights, rm.passengers
    rng = rng_for(cfg.seed, rm.dep_iata, rm.arr_iata, rm.month_start.isoformat())
    levels = sorted({a.seats for a in aircraft})

    # 1. When: weekly program.
    days, counts = daily_counts(
        n, rm.month_start.year, rm.month_start.month, cfg.weekday_weights, rng
    )
    if counts.max(initial=0) > MAX_SLOTS:
        raise CalibrationError(f"{rm.dep_iata}->{rm.arr_iata}: more than {MAX_SLOTS} flights a day")
    flight_dates = np.repeat(np.array(days, dtype=object), counts)
    slots = np.concatenate([np.arange(c) for c in counts]) if n else np.array([], dtype=int)

    # 2. Passenger mix rates per flight.
    holiday = np.array([_holiday(d) for d in flight_dates], dtype=bool)
    family = cfg.market_family_factor.get(rm.home_country, 1.0)
    infant_rate = (
        np.where(holiday, cfg.infant_rate["school_holiday"], cfg.infant_rate["normal"]) * family
    )
    child_rate = (
        np.where(holiday, cfg.child_rate["school_holiday"], cfg.child_rate["normal"]) * family
    )

    # 3. Aircraft: mix of sizes around Eurostat's average seats per flight.
    avg_seats = (rm.seats / n) if rm.seats else cfg.default_seats_per_flight
    seats = seat_mix(n, avg_seats, levels, rng)

    infants_total = int(round(total * float(np.average(infant_rate, weights=seats))))
    seated_total = total - infants_total
    seats = ensure_capacity(seats, seated_total, levels)
    if seated_total > seats.sum():  # only if even the largest aircraft are too small
        seated_total = int(seats.sum())
        infants_total = total - seated_total

    # 4. Passengers: exact monthly total, random spread, never above seats.
    # The randomness goes on the EMPTY seats: the month's empty seats are spread over
    # the flights. (Spreading passengers instead would push many flights to exactly
    # 100% full, because every flight that "wants" more than its seats is capped.)
    empty_total = int(seats.sum()) - seated_total
    noise = rng.lognormal(0.0, cfg.empty_seat_noise_sigma, n)
    seated = seats - allocate(empty_total, seats * noise, seats)
    infant_caps = np.minimum(np.floor(seats * cfg.max_infant_share_of_seats), seated)
    infants = allocate(infants_total, seated * infant_rate + 1e-6, infant_caps)

    # 5. Split seated passengers into children and adults (each infant needs an adult).
    child_share_of_seated = np.clip(child_rate / (1 - infant_rate), 0, 1)
    children = np.minimum(rng.binomial(seated, child_share_of_seated), seated - infants)
    adults = seated - children
    female = rng.binomial(adults, cfg.female_share_of_adults)

    # 6. Who flies it: aircraft type and airline per slot.
    types_by_seats: dict[int, list[str]] = {}
    for a in aircraft:
        types_by_seats.setdefault(a.seats, []).append(a.type_code)
    aircraft_type = np.empty(n, dtype=object)
    for level, types in types_by_seats.items():
        idx = np.flatnonzero(seats == level)
        aircraft_type[idx] = np.array(types, dtype=object)[rng.integers(len(types), size=len(idx))]

    pair = f"{rm.pair_index}"
    carrier_tuple = tuple(carriers)
    carrier = [carrier_for_slot(cfg.seed, pair, int(s), carrier_tuple) for s in slots]
    flight_no = (
        FLIGHT_NO_BASE
        + FLIGHT_NOS_PER_ROUTE * rm.pair_index
        + 2 * slots
        + (0 if rm.outbound else 1)
    )

    return pd.DataFrame(
        {
            "route_month_id": rm.route_month_id,
            "carrier_code": carrier,
            "flight_no": flight_no.astype(str),
            "dep_airport_key": rm.dep_airport_key,
            "arr_airport_key": rm.arr_airport_key,
            "flight_date": flight_dates,
            "aircraft_type": aircraft_type,
            "seats": seats,
            "pax_male": adults - female,
            "pax_female": female,
            "pax_child": children,
            "pax_infant": infants,
        }
    )


# ---------- all route-months ----------


def build_route_months(df: pd.DataFrame, partner_iata: set[str]) -> tuple[list[RouteMonth], int]:
    """df columns: route_month_id, dep_iata, arr_iata, dep_country, arr_country,
    dep_airport_key, arr_airport_key, month_start, passengers_on_board, seats, flights.
    Returns (route months to generate, number skipped because data is missing)."""
    usable = df.dropna(subset=["passengers_on_board", "flights"])
    usable = usable[usable["flights"] > 0]
    skipped = len(df) - len(usable)

    def home(r) -> str:
        return r.dep_iata if r.arr_iata in partner_iata else r.arr_iata

    pairs = sorted(
        {
            (home(r), r.arr_iata if r.arr_iata in partner_iata else r.dep_iata)
            for r in usable.itertuples()
        }
    )
    pair_index = {p: i for i, p in enumerate(pairs)}

    out = []
    for r in usable.itertuples():
        outbound = r.arr_iata in partner_iata
        h = home(r)
        partner = r.arr_iata if outbound else r.dep_iata
        out.append(
            RouteMonth(
                route_month_id=int(r.route_month_id),
                dep_iata=r.dep_iata,
                arr_iata=r.arr_iata,
                dep_airport_key=int(r.dep_airport_key),
                arr_airport_key=int(r.arr_airport_key),
                home_country=r.dep_country if outbound else r.arr_country,
                outbound=outbound,
                pair_index=pair_index[(h, partner)],
                month_start=pd.Timestamp(r.month_start).date(),
                passengers=int(r.passengers_on_board),
                seats=None if pd.isna(r.seats) else int(r.seats),
                flights=int(r.flights),
            )
        )
    return out, skipped


def generate(
    route_months: list[RouteMonth],
    aircraft: list[Aircraft],
    carriers: list[Carrier],
    cfg: MixConfig,
) -> pd.DataFrame:
    frames = [generate_route_month(rm, aircraft, carriers, cfg) for rm in route_months]
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def calibration_errors(flights: pd.DataFrame, route_months: list[RouteMonth]) -> pd.DataFrame:
    """Route-months where flights do not add up to the real totals (should be empty)."""
    expected = pd.DataFrame(
        {
            "route_month_id": [r.route_month_id for r in route_months],
            "expected_pax": [r.passengers for r in route_months],
            "expected_flights": [r.flights for r in route_months],
        }
    )
    pax_cols = ["pax_male", "pax_female", "pax_child", "pax_infant"]
    actual = (
        flights.assign(pax_total=flights[pax_cols].sum(axis=1))
        .groupby("route_month_id")
        .agg(actual_pax=("pax_total", "sum"), actual_flights=("pax_total", "size"))
        .reset_index()
    )
    merged = expected.merge(actual, on="route_month_id", how="left").fillna(0)
    bad = (merged["expected_pax"] != merged["actual_pax"]) | (
        merged["expected_flights"] != merged["actual_flights"]
    )
    return merged[bad]
