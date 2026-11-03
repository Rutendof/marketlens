# MarketLens

Exploring food prices, market trends and supply chain insights through open data and analytics.

MarketLens is a country-neutral food supply chain and market price intelligence platform, built as a
data science and full-stack software engineering learning project. It integrates freely available public
food price datasets to support historical price exploration, market comparisons, seasonal analysis, data
quality assessment and experimental forecasting.

> Learning project. Prices shown are historical records from public datasets. They are not current,
> not representative of every market, and forecasts are not predictions of guaranteed future prices.

## Stack

| Layer | Tools |
| --- | --- |
| Frontend | Next.js 16 (App Router), TypeScript, Tailwind CSS, Recharts |
| Backend | Python 3.11, FastAPI, SQLAlchemy 2, Alembic |
| Data | PostgreSQL 17, pandas, NumPy |
| Dev | Docker Compose, pytest, ESLint |

## Repository layout

```
backend/     FastAPI app, ingestion pipeline, Alembic migrations, tests
frontend/    Next.js app
data/        raw/ and processed/ are git-ignored; sample/ holds small committed fixtures
notebooks/   exploratory analysis
docs/        architecture, data sources, methodology
```

## Running locally

Prerequisites: Docker Desktop, Python 3.11, Node 24.

```bash
cp .env.example .env          # then set POSTGRES_PASSWORD (and the same value in DATABASE_URL)
docker compose up -d --build  # db on :5440, API on :8010, web on :3001
```

Open http://localhost:3001 — the status panel should show the API and database as connected.
API docs are at http://localhost:8010/docs.

### Developing without containers for the app

```bash
docker compose up -d db

cd backend
py -3.11 -m venv .venv
.venv/Scripts/pip install -r requirements-dev.txt   # macOS/Linux: .venv/bin/pip
.venv/Scripts/python -m alembic upgrade head
.venv/Scripts/python -m uvicorn app.main:app --reload --port 8010

cd ../frontend
npm install
npm run dev                                         # http://localhost:3001
```

### Tests

```bash
cd backend && .venv/Scripts/python -m pytest
cd frontend && npm run lint
```

## Data sources and licences

See [docs/data_sources.md](docs/data_sources.md). Raw downloads are not committed; each source's licence
and attribution are recorded with the imported data.
