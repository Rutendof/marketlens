# MarketLens

Exploring food prices, market trends and supply chain insights through open data and analytics.

MarketLens is a country-neutral food price intelligence platform, built as a data science and full-stack
engineering learning project. It imports freely available public food price data, validates and cleans it,
stores it in PostgreSQL, and serves it through a FastAPI backend to an interactive Next.js dashboard.

![Price analysis: annual USD producer prices for one commodity in one market](docs/screenshots/price-analysis.png)

> **Learning project.** Prices are historical records from public datasets. They are not current prices, may
> not represent every market, and nothing here is a forecast of future prices.

## What it does today

- **Repeatable ingestion pipeline** for FAOSTAT Producer Prices: 1.32 million source rows → 886,061 price
  records in about 2½ minutes, inside a single transaction.
- **Data quality reporting.** Every rejected row gets a reason (zero price, unparseable value, invalid
  period, unknown flag, duplicate), and each import stores a quality report. An import is refused outright
  if more than 5% of in-scope rows are invalid.
- **Idempotent imports.** The same file is detected by its SHA-256 and skipped. A revised file updates only
  the rows that changed and reports inserted / updated / unchanged counts.
- **Price history API** that splits data into *comparable series*. Prices are never merged across
  currency, unit, price type or reporting frequency.
- **Price analysis page** with category, commodity and market filters, shareable URLs, stat tiles, a line
  chart that shows gaps where the source has no data, a data-table view, and source attribution.

![Monthly local-currency series in dark mode, with gaps where months were not reported](docs/screenshots/price-analysis-monthly-dark.png)

## Design decisions worth reading

These came out of profiling the data before writing the pipeline. The notebook is in
[`notebooks/exploratory_analysis.ipynb`](notebooks/exploratory_analysis.ipynb).

| Decision | Why |
| --- | --- |
| Each price records its **currency scope** (`iso` or `local`) | FAOSTAT's `LCU` means "this country's own currency". Two `LCU` prices from different markets are different currencies, so only the USD series is offered as comparable. |
| **Annual and monthly** prices are separate series | The source mixes both. A `frequency` column and a `period_start` date keep "the 2020 annual value" distinct from "January 2020". |
| The **price index is excluded** and **aggregate items** (e.g. "Cereals, primary") are skipped | An index isn't a price, and aggregates would double-count their components. Both are counted as *excluded*, not *rejected*. |
| **Seasonally fair change figure** | For monthly data, "change over period" compares the first and last 12-month averages; comparing two single months mostly measures the season. When too few months are reported to compare fairly, no figure is shown. |
| **Gaps stay visible** | The chart breaks the line where the source has no value instead of drawing a straight segment across missing months. |
| **Neutral market labels** | The interface shows "Market A", "Market B", …. The original geography is kept in the database for provenance but never returned by the API. |

More detail: [database design](docs/database_design.md) · [data sources and licences](docs/data_sources.md).

## Architecture

```mermaid
flowchart LR
    raw[Public dataset<br/>CSV download] --> cli[Import CLI]
    subgraph backend [Python backend]
        cli --> adapt[Source adapter<br/>validate + transform]
        adapt --> qa[Quality report<br/>+ rejection gate]
        qa --> load[Loader<br/>COPY + upsert]
        api[FastAPI<br/>REST endpoints]
    end
    load --> db[(PostgreSQL)]
    db --> api
    api --> web[Next.js<br/>price analysis UI]
```

| Layer | Tools |
| --- | --- |
| Frontend | Next.js 16 (App Router), TypeScript, Tailwind CSS, Recharts |
| Backend | Python 3.11, FastAPI, SQLAlchemy 2, Alembic, pandas |
| Database | PostgreSQL 17 |
| Tooling | Docker Compose, pytest, ESLint, GitHub Actions |

```
backend/     FastAPI app, ingestion pipeline (app/pipeline), migrations, tests
frontend/    Next.js app
data/        raw/ and processed/ are git-ignored; downloads stay local
notebooks/   exploratory analysis
docs/        database design, data sources, screenshots
```

## Running locally

Prerequisites: Docker Desktop, Python 3.11, Node 24.

```bash
cp .env.example .env          # set POSTGRES_PASSWORD, and the same value in DATABASE_URL
docker compose up -d --build  # database :5440, API :8010, web :3001
```

### Load the data

Download the FAOSTAT Producer Prices bulk file (about 12 MB zipped) and import it:

```bash
mkdir -p data/raw/faostat_prices && cd data/raw/faostat_prices
curl -LO "https://bulks-faostat.fao.org/production/Prices_E_All_Data_(Normalized).zip"
unzip "Prices_E_All_Data_(Normalized).zip" && cd ../../../backend

py -3.11 -m venv .venv && .venv/Scripts/pip install -r requirements-dev.txt   # macOS/Linux: .venv/bin/...
.venv/Scripts/python -m alembic upgrade head
.venv/Scripts/python -m app.cli import-faostat "../data/raw/faostat_prices/Prices_E_All_Data_(Normalized).csv" \
    --downloaded-at 2026-11-03 --source-last-modified 2026-10-09
```

Then open http://localhost:3001/analysis. API docs are at http://localhost:8010/docs.

### Tests

```bash
cd backend && .venv/Scripts/python -m pytest    # unit, integration (creates a <db>_test database) and API tests
cd frontend && npm run lint && npx tsc --noEmit
```

## API

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/api/health` | API and database status |
| GET | `/api/commodities` | List commodities (filter by `category`, `market_id`) |
| GET | `/api/commodities/search?q=` | Search commodities by name |
| GET | `/api/commodities/categories` | Categories with commodity counts |
| GET | `/api/commodities/{id}` | One commodity |
| GET | `/api/markets` | List markets (filter by `commodity_id`, `market_type`) |
| GET | `/api/markets/search?q=` | Search markets by label |
| GET | `/api/markets/{id}` | One market |
| GET | `/api/prices/history` | Comparable price series for a commodity in a market (`frequency`, `currency`, `start`, `end`) |

## Roadmap

- [x] Project setup, Docker Compose, migrations
- [x] FAOSTAT ingestion with quality reports
- [x] Price history API and price analysis page
- [ ] Dashboard overview, commodity and market explorers, dataset management pages
- [ ] Market comparison (USD series only, with explanations when series aren't comparable)
- [ ] Second source: FAO GIEWS monthly retail and wholesale prices
- [ ] Seasonal analysis and anomaly detection
- [ ] Forecasting experiments with chronological evaluation
- [ ] Data export with attribution

## Data and licence

FAO. 2026. FAOSTAT: Producer Prices. Accessed on 3 November 2026. https://www.fao.org/faostat/en/#data/PP.
Licence: CC-BY-4.0. MarketLens is not endorsed by FAO. Raw files are not redistributed in this repository.
