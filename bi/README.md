# Power BI report

Load factor, seasonality and source markets for the routes between Antalya and Germany, the Netherlands and Belgium, 2022 to 2024.

![Overview page](../docs/images/bi-overview.png)

| Page | Question it answers |
|---|---|
| Overview | How big is the traffic, and how does it compare with last year? |
| [Route performance](../docs/images/bi-routes.png) | Which routes are full, and which have empty seats? |
| [Seasonality](../docs/images/bi-seasonality.png) | Which months are busy, and which are full? |
| [Source markets](../docs/images/bi-markets.png) | Which countries and cities do passengers come from? |
| [Route detail](../docs/images/bi-detail.png) | One route, month by month. Right-click a route on Route performance > Drill through. |

## Open it

You need Power BI Desktop (Windows, free) and the database from the [main README](../README.md).

1. Open `PaxScope.pbip`.
2. If your database is not at `localhost:5434`, change `Server` under Transform data > Edit parameters. `.env.example` uses port 5432.
3. Press Refresh. When asked, choose **Database** and enter `POSTGRES_USER` and `POSTGRES_PASSWORD` from your `.env`. Accept the unencrypted connection, the database is on your own computer.

The repository holds no data and no password: Power BI keeps both on your computer.

## Files

The report is a Power BI project (`.pbip`), so Git shows changes line by line, unlike a binary `.pbix`.

- `PaxScope.SemanticModel/`: tables, relationships and measures (TMDL)
- `PaxScope.Report/`: pages, visuals and theme (PBIR)
- `check.dax`: query that returns the table under Measures

## Data model

The report reads four views in the database schema `bi` (created by [migration 0005](../db/versions/0005_bi_views.py), tested in [test_bi_views.py](../api/tests/test_bi_views.py)):

```
route ──< traffic >── date          real: Eurostat, per route and month
route ──< passenger_mix >── date    synthetic: generated flights, per route and day
```

Passengers, seats, flights and load factor are **real**. Only the child and infant share comes from the **synthetic** flights, and the report says so next to it.

## Measures

The measures are in [traffic.tmdl](PaxScope.SemanticModel/definition/tables/traffic.tmdl) and [passenger_mix.tmdl](PaxScope.SemanticModel/definition/tables/passenger_mix.tmdl). [check.dax](check.dax) returns this table:

| Year | Passengers | Seats | Flights | Load factor | Seat gap | Passengers YoY | Load factor YoY | Child + infant share |
|---|---|---|---|---|---|---|---|---|
| 2022 | 7,592,756 | 8,634,579 | 45,700 | 87.9% | 1,041,823 | – | – | 14.6% |
| 2023 | 8,895,328 | 10,278,297 | 53,582 | 86.5% | 1,382,969 | +17.2% | −1.4 pp | 14.4% |
| 2024 | 9,211,261 | 10,311,653 | 53,822 | 89.3% | 1,100,392 | +3.6% | +2.8 pp | 14.0% |

**Load factor differs slightly from the web app.** The monthly data has one passenger total that cannot be split, so infants are included here. The web app works per flight and leaves them out, because they have no seat.
