# Architecture

```mermaid
flowchart LR
    subgraph sources [Open data]
        E[Eurostat API<br/>monthly route traffic]
        O[OurAirports CSV<br/>airports]
    end

    subgraph etl [ETL, Python]
        X[extract, clean,<br/>quality checks]
        G[synthetic flight<br/>generator]
    end

    subgraph db [PostgreSQL]
        D[(dimensions)]
        M[(fact_route_month<br/>real)]
        F[(fact_flight<br/>synthetic)]
        V[[bi views]]
    end

    E --> X
    O --> X
    X --> D
    X --> M
    M --> G --> F
    F -. must add up to .-> M

    D --> V
    M --> V
    F --> V
    F --> A[FastAPI] --> W[React app]
    D --> A
    V --> P[Power BI report<br/>planned for v1.1]
```

Every table and column is described in the [data dictionary](data_dictionary.md).

## How it runs

| | Local | Live demo |
|---|---|---|
| Web app | Vite dev server | Static files on Vercel, at `/` |
| API | Uvicorn, `api.main:app` | Vercel Function, `api.vercel:app`, at `/api` |
| Database | PostgreSQL 16 in Docker | PostgreSQL 18 on Neon |

The ETL is run by hand. The data is historical and does not change between runs.

## Decisions

**Synthetic flights, calibrated to real totals.** Airlines do not publish passengers per flight. The generator splits each real monthly total into flights, and the load fails if the flights do not add up to it exactly. The same seed always gives the same flights.

**The database does the filtering, sorting and paging.** The browser only ever holds one page of the 153,000 flights. `/flights` first finds the ids of that page in `fact_flight` alone and joins the dimension tables for those rows only. Sorting by a joined airport code made PostgreSQL pick a plan that took over 6 seconds; looking up the codes first brought it under 200 ms for the first page.

**One set of filters.** The table, the summary cards and the CSV export use the same filter class, so they cannot disagree about which flights are selected.

**The URL holds the search.** Filters, sorting, page and the opened flight are in the address, so links can be shared and the Back button works. Invalid values in a link are ignored.

**API types are generated.** The TypeScript types come from the API's OpenAPI schema. Renaming a field in Python breaks the web build, not the page.

**CSV is streamed.** The full export (12 MB) is read and sent 2,000 rows at a time, so it never sits in memory as a whole.

**Load factor is a ratio of sums.** Averages divide all seated passengers by all seats. Averaging the percentages of single flights would give a half-empty small aircraft the same weight as a full large one.

## Known limits

- Airline shares come out near 59 / 31 / 11 percent instead of the configured 50 / 30 / 20: an airline is drawn per daily slot, and the first slots of a day fly more often.
- School holidays are an approximation for all three countries together. They only affect the share of children in the synthetic data.
- Sorting the unfiltered table by another column and jumping to a late page takes 300 to 450 ms.
