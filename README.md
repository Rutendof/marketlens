# MarketLens

Exploring food prices, market trends and supply chain insights through open data and analytics.

MarketLens is a food price intelligence platform, built as a data science and full-stack
engineering learning project. It imports freely available public food price data, validates and cleans it,
stores it in PostgreSQL, and serves it through a FastAPI backend to an interactive Next.js dashboard.

![Price analysis: annual USD producer prices for one commodity in one market](docs/screenshots/price-analysis.png)

> **Learning project.** Prices are historical records from public datasets. They are not current prices, may
> not represent every market, and nothing here is a forecast of future prices.

## What it does today

- **Two public sources.** FAOSTAT Producer Prices (national farm prices for 182 countries, 1991–2025) and WFP
  Global Food Prices (monthly retail and wholesale prices from 2,703 town and city markets in 71 countries).
- **Repeatable ingestion pipeline** with one adapter per source: FAOSTAT's 1.32 million source rows → 886,061
  price records in about 2½ minutes; WFP's 2026 file → 555,050 records in under 2 minutes, each in a single
  transaction.
- **Data quality reporting.** Every rejected row gets a reason (zero price, unparseable value, invalid
  period, unknown flag, duplicate), and each import stores a quality report. An import is refused outright
  if more than 5% of in-scope rows are invalid.
- **Idempotent imports.** The same file is detected by its SHA-256 and skipped. A revised file updates only
  the rows that changed and reports inserted / updated / unchanged counts.
- **Price history API** that splits data into *comparable series*. Prices are never merged across
  currency, unit, price type or reporting frequency.
- **Price analysis page** with category, commodity and market filters, shareable URLs, stat tiles, a line
  chart that shows gaps where the source has no data, a data-table view, and source attribution.
- **Overview dashboard** with headline figures, records per year, which series can be compared, and when the
  data was last loaded.
- **Market comparison.** One commodity in up to five markets on a single chart, using USD prices only. A
  market without them is listed with the reason, and change is measured over the years every market reports.
- **Commodity gallery.** Every commodity as a card with a photo, searchable and filterable by category. The most widely
  reported ones show the median USD price across markets and its change from the year before.
- **Commodity and market explorers.** Pick a commodity to see every market that reports it, or a market to see
  every commodity. Each row shows years covered and the latest USD price, with its year, and links to the
  analysis page.
- **Dataset pages** with provenance, every import attempt and its full quality report (why rows were
  rejected or excluded). They are read-only: imports run from the CLI.
- **Power BI report** over a read-only `reporting` star schema: overview, price trends, city markets and data
  quality pages. Price measures stay blank when a selection mixes series, so the report follows the same
  comparability rule as the app. See [reporting with Power BI](docs/reporting.md).

![Overview: price records, products, countries and city markets, with the most widely reported products](docs/screenshots/overview.png)

![A WFP city market: wholesale maize in Nairobi, in US dollars as converted by WFP, with the conversion labelled](docs/screenshots/price-analysis-city-market.png)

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
| **Two kinds of market** | FAOSTAT prices are national averages, so a FAOSTAT "market" is a whole country, shown by its name. WFP markets are real towns and city markets with retail and wholesale prices. Both link to one country through an ISO 3166 reference table (FAOSTAT uses M49 codes, WFP ISO3). |
| **WFP instead of GIEWS** | The roadmap first named FAO GIEWS for city prices, but GIEWS publishes no bulk download or data licence. WFP's dataset on HDX covers the same ground under CC BY-IGO. |
| **WFP's dollar prices are labelled as conversions** | WFP publishes each price in local currency plus its own USD conversion, whose exchange rate varies even within a country and month. The local price is stored as the observation; the USD value is a separate `converted` record and is always labelled as WFP's conversion. |
| **Products aren't merged across sources** | WFP's "Maize (white)" and FAOSTAT's "Maize (corn)" are different products with different units and price types, so each source keeps its own product list. |
| **Explorers rank markets on USD only** | The latest-price column uses the USD annual series, the one price that means the same thing everywhere, and always shows its year, because markets stop reporting in different years. |
| **Gallery change compares the same markets** | The year-on-year change is the median of each market's own change, over markets that reported both years. Comparing two medians would move whenever a different set of markets reports. |
| **Comparison change uses shared years only** | Each market's change runs between the first and last years *every* charted market reports, so a market that started reporting later isn't measured over a different span. |
| **Import errors are published selectively** | Known failures (bad structure, too many rejected rows) show their message. Unexpected errors show only their type, since a database error can quote internal identifiers. |

More detail: [database design](docs/database_design.md) · [data sources and licences](docs/data_sources.md) ·
[reporting with Power BI](docs/reporting.md).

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
    db --> rep[reporting views<br/>read-only login] --> pbi[Power BI<br/>report]
```

| Layer | Tools |
| --- | --- |
| Frontend | Next.js 16 (App Router), TypeScript, Tailwind CSS, Recharts |
| Backend | Python 3.11, FastAPI, SQLAlchemy 2, Alembic, pandas |
| Database | PostgreSQL 17 |
| Reporting | Power BI Desktop (PBIP project: TMDL model, PBIR report) |
| Tooling | Docker Compose, pytest, ESLint, GitHub Actions |

```
backend/     FastAPI app, ingestion pipeline (app/pipeline), migrations, tests
frontend/    Next.js app
data/        raw/ and processed/ are git-ignored; downloads stay local
notebooks/   exploratory analysis
powerbi/     Power BI project (MarketLens.pbip), its generator (tools/) and the read-only login script
docs/        database design, data sources, reporting, screenshots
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

WFP prices come from [HDX](https://data.humdata.org/dataset/global-wfp-food-prices). HDX blocks scripted
downloads, so save the yearly files (`wfp_food_prices_global_<year>.csv`) from the page in a browser into
`data/raw/wfp_prices/`, then:

```bash
.venv/Scripts/python -m app.cli import-wfp ../data/raw/wfp_prices/wfp_food_prices_global_2026.csv \
    --downloaded-at 2026-11-04 --source-last-modified 2026-11-04
```

Then open http://localhost:3001/analysis. API docs are at http://localhost:8010/docs. For the Power BI report, see
[reporting with Power BI](docs/reporting.md).

### Tests

```bash
cd backend && .venv/Scripts/python -m pytest    # unit, integration (creates a <db>_test database) and API tests
cd frontend && npm run lint && npx tsc --noEmit
```

## API

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/api/health` | API and database status |
| GET | `/api/commodities` | List commodities (filter by `category`, `market_id`, `code_system`: `CPC` for FAOSTAT, `WFP`) |
| GET | `/api/commodities/search?q=` | Search commodities by name |
| GET | `/api/commodities/categories` | Categories with commodity counts |
| GET | `/api/commodities/summary` | Every commodity with coverage, median USD price across markets and same-market change |
| GET | `/api/commodities/{id}` | One commodity |
| GET | `/api/markets` | List markets (filter by `commodity_id`, `market_type`) |
| GET | `/api/markets/search?q=` | Search markets by label |
| GET | `/api/markets/{id}` | One market |
| GET | `/api/commodities/{id}/markets` | Markets reporting a commodity, with coverage and latest USD price |
| GET | `/api/markets/{id}/commodities` | Commodities reported in a market, with coverage and latest USD price |
| GET | `/api/prices/compare` | One commodity in up to five markets (`market_id` repeated) on the USD series |
| GET | `/api/prices/history` | Comparable price series for a commodity in a market (`frequency`, `currency`, `start`, `end`) |
| GET | `/api/overview` | Totals, records per year, series types, last successful import |
| GET | `/api/datasets` | Datasets with record counts, coverage and latest import |
| GET | `/api/datasets/{id}` | One dataset with its import history (`imports_limit`) |
| GET | `/api/imports/{id}` | One import attempt with its quality report |

## Roadmap

- [x] Project setup, Docker Compose, migrations
- [x] FAOSTAT ingestion with quality reports
- [x] Price history API and price analysis page
- [x] Dashboard overview, commodity and market explorers, dataset pages
- [x] Market comparison (USD series only, with explanations when series aren't comparable)
- [x] Second source: WFP monthly retail and wholesale prices from city markets (replacing FAO GIEWS, which has no bulk download)
- [x] Power BI report over a read-only reporting schema
- [ ] City market explorer in the web app (WFP markets are in price analysis and Power BI today)
- [ ] WFP history: import the 1990–2025 yearly files
- [ ] Seasonal analysis and anomaly detection
- [ ] Forecasting experiments with chronological evaluation
- [ ] Data export with attribution

## Data and licence

Commodity photos come from Wikimedia Commons under CC0, public-domain and CC BY / BY-SA licences. They are
fetched once by [`scripts/fetch_commodity_images.py`](scripts/fetch_commodity_images.py), cropped and stripped
of metadata, and credited on the app's Photo credits page. Generic items such as "Other fruits, n.e.c." keep a
category icon instead.

FAO. 2026. FAOSTAT: Producer Prices. Accessed on 3 November 2026. https://www.fao.org/faostat/en/#data/PP.
Licence: CC-BY-4.0. MarketLens is not endorsed by FAO. Raw files are not redistributed in this repository.

World Food Programme. 2026. Global - Food Prices. Humanitarian Data Exchange. Accessed on 4 November 2026.
https://data.humdata.org/dataset/global-wfp-food-prices. Licence: CC BY-IGO. MarketLens is not endorsed by WFP.

Country names and codes (`backend/app/reference/countries.csv`) follow ISO 3166-1.
