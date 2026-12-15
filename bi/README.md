# Power BI report

> **Status:** the data model and measures below are ready. The report file follows in v1.1.

Load factor, seasonality and source markets for the routes between Antalya and Germany, the Netherlands and Belgium, 2022 to 2024.

## Data model

The report reads four views in the database schema `bi` (created by [migration 0005](../db/versions/0005_bi_views.py), tested in [test_bi_views.py](../api/tests/test_bi_views.py)):

```
route ──< traffic >── date          real: Eurostat, per route and month
route ──< passenger_mix >── date    synthetic: generated flights, per route and day
```

Passengers, seats, flights and load factor are **real**. Only the child and infant share comes from the **synthetic** flights, and the report says so next to it.

## Measures

All measures are in [measures.dax](measures.dax), with a query that returns this table:

| Year | Passengers | Seats | Flights | Load factor | Seat gap | Passengers YoY | Load factor YoY | Child + infant share |
|---|---|---|---|---|---|---|---|---|
| 2022 | 7,592,756 | 8,634,579 | 45,700 | 87.9% | 1,041,823 | – | – | 14.6% |
| 2023 | 8,895,328 | 10,278,297 | 53,582 | 86.5% | 1,382,969 | +17.2% | −1.4 pp | 14.4% |
| 2024 | 9,211,261 | 10,311,653 | 53,822 | 89.3% | 1,100,392 | +3.6% | +2.8 pp | 14.0% |

**Load factor differs slightly from the web app.** The monthly data has one passenger total that cannot be split, so infants are included here. The web app works per flight and leaves them out, because they have no seat.

## Refresh the data

Load the database as described in the [main README](../README.md), then use Refresh in Power BI Desktop. If your database is not at the address saved in the report, change it under Transform data > Data source settings. The file contains the data but no password.
