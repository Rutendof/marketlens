"""countries reference table and reporting views (Power BI)

Revision ID: c3e8f1a2d5b7
Revises: a7c2d4e9b1f0
Create Date: 2026-11-04 16:10:00

The `reporting` schema is a read-only star schema over the core tables, shaped for BI tools: one fact view of
prices, dimension views for products, markets, countries, datasets and dates, and a fact view of imports. Views
hold no data, so they never drift from the core tables. See docs/reporting.md.
"""
import csv
from collections.abc import Sequence
from pathlib import Path

import sqlalchemy as sa
from alembic import op

revision: str = "c3e8f1a2d5b7"
down_revision: str | None = "a7c2d4e9b1f0"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

COUNTRIES_CSV = Path(__file__).resolve().parents[2] / "app" / "reference" / "countries.csv"

VIEWS = {
    "dim_country": """
        SELECT iso3 AS country_iso3, m49 AS country_m49, name AS country_name
        FROM countries
    """,
    "dim_product": """
        SELECT c.id AS product_id,
               c.name AS product_name,
               c.category,
               CASE c.source_code_system WHEN 'CPC' THEN 'FAOSTAT' ELSE c.source_code_system END AS source,
               c.source_code_system AS code_system,
               c.source_code AS product_code
        FROM commodities c
    """,
    # FAOSTAT markets carry an M49 code and WFP markets an ISO3 code; both resolve to one country here.
    "dim_market": """
        SELECT m.id AS market_id,
               m.source_name AS market_name,
               CASE m.market_type WHEN 'producer' THEN 'Country' WHEN 'city' THEN 'City market'
                                  ELSE initcap(m.market_type) END AS market_type,
               CASE WHEN m.source_market_id LIKE 'faostat:%' THEN 'FAOSTAT'
                    WHEN m.source_market_id LIKE 'wfp:%' THEN 'WFP' END AS source,
               coalesce(by_iso.iso3, by_m49.iso3) AS country_iso3,
               coalesce(by_iso.name, by_m49.name, CASE WHEN m.market_type = 'producer' THEN m.source_name END)
                   AS country_name,
               m.region_label AS region
        FROM markets m
        LEFT JOIN countries by_iso ON m.market_type = 'city' AND by_iso.iso3 = m.source_country_code
        LEFT JOIN countries by_m49 ON m.market_type = 'producer' AND by_m49.m49 = m.source_country_code
    """,
    "dim_dataset": """
        SELECT id AS dataset_id, dataset_name,
               CASE WHEN dataset_name LIKE 'FAOSTAT%' THEN 'FAOSTAT' WHEN source_name LIKE 'World Food%' THEN 'WFP'
                    ELSE source_name END AS source,
               source_name AS publisher, source_url, licence, attribution, source_last_modified, imported_at
        FROM datasets
    """,
    # Daily calendar covering every period, so BI tools can mark it as the date table.
    "dim_date": """
        SELECT d::date AS date,
               extract(year FROM d)::int AS year,
               extract(quarter FROM d)::int AS quarter,
               extract(month FROM d)::int AS month,
               to_char(d, 'Mon') AS month_name,
               to_char(d, 'YYYY-MM') AS year_month,
               date_trunc('month', d)::date AS month_start
        FROM generate_series(
            (SELECT date_trunc('year', coalesce(min(period_start), current_date)) FROM price_records),
            (SELECT (date_trunc('year', greatest(coalesce(max(period_start), current_date), current_date))
                     + interval '1 year - 1 day') FROM price_records),
            interval '1 day') AS d
    """,
    # `series` names the comparable series a price belongs to. Averaging prices across different series
    # (currencies, units, price types or frequencies) is meaningless, so measures should filter on it.
    "fact_price": """
        SELECT p.id AS price_id,
               p.dataset_id,
               p.commodity_id AS product_id,
               p.market_id,
               p.period_start AS period,
               extract(year FROM p.period_start)::int AS year,
               p.frequency,
               p.price::double precision AS price,
               p.currency,
               CASE WHEN p.currency = 'USD' THEN 'US dollars' ELSE 'Local currency' END AS currency_kind,
               p.unit,
               p.price_type,
               p.record_type,
               p.price_type || ' · ' || p.currency || '/' || p.unit || ' · ' || p.frequency AS series
        FROM price_records p
    """,
    "fact_import": """
        SELECT l.id AS import_id,
               l.dataset_id,
               l.file_name,
               l.status,
               l.started_at,
               l.completed_at,
               l.started_at::date AS import_date,
               l.records_processed AS rows_read,
               l.records_inserted AS records_inserted,
               l.records_updated AS records_updated,
               l.records_rejected AS rows_rejected,
               (q.report_data ->> 'rows_excluded')::int AS rows_excluded,
               q.validation_status,
               q.missing_values,
               q.duplicate_records,
               q.invalid_prices
        FROM data_import_logs l
        LEFT JOIN data_quality_reports q ON q.import_log_id = l.id
    """,
}


def upgrade() -> None:
    countries = op.create_table(
        "countries",
        sa.Column("iso3", sa.String(3), primary_key=True),
        sa.Column("m49", sa.String(3), nullable=False, unique=True),
        sa.Column("name", sa.String(100), nullable=False),
    )
    with COUNTRIES_CSV.open(encoding="utf-8") as handle:
        op.bulk_insert(countries, list(csv.DictReader(handle)))

    op.execute("CREATE SCHEMA reporting")
    op.execute("COMMENT ON SCHEMA reporting IS 'Read-only star schema for BI tools (Power BI). See docs/reporting.md.'")
    for name, query in VIEWS.items():
        op.execute(f"CREATE VIEW reporting.{name} AS {query}")


def downgrade() -> None:
    for name in reversed(VIEWS):
        op.execute(f"DROP VIEW IF EXISTS reporting.{name}")
    op.execute("DROP SCHEMA IF EXISTS reporting")
    op.drop_table("countries")
