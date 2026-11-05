"""Loads canonical records into Postgres inside the caller's transaction.

Prices go through a temporary staging table filled with COPY, then a single INSERT ... ON CONFLICT
resolves commodity/market ids and upserts. Rows whose values are unchanged are left alone, so
re-importing the same data reports zero inserts and zero updates.
"""
import uuid
from dataclasses import dataclass

import pandas as pd
from sqlalchemy import Connection, bindparam, func, select, text
from sqlalchemy.dialects.postgresql import insert

from app.models import Commodity, Market
from app.services.labels import neutral_market_label

_STAGING_COLUMNS = [
    "commodity_code_system", "commodity_source_code", "market_source_id", "period_start", "frequency", "price", "currency",
    "currency_scope", "unit", "price_type", "record_type", "source_flag",
]


@dataclass
class LoadResult:
    inserted: int
    updated: int
    unchanged: int
    commodities_added: int
    markets_added: int


def _upsert_commodities(conn: Connection, records: pd.DataFrame) -> int:
    rows = (
        records[["commodity_code_system", "commodity_source_code", "commodity_name", "commodity_category"]]
        .drop_duplicates(["commodity_code_system", "commodity_source_code"])
        .rename(columns={"commodity_code_system": "source_code_system", "commodity_source_code": "source_code",
                         "commodity_name": "name", "commodity_category": "category"})
    )
    before = conn.scalar(select(func.count()).select_from(Commodity))
    stmt = insert(Commodity).values([{"id": uuid.uuid4(), **r} for r in rows.to_dict("records")])
    conn.execute(stmt.on_conflict_do_update(
        index_elements=["source_code_system", "source_code"],
        set_={"name": stmt.excluded.name, "category": stmt.excluded.category},
    ))
    return conn.scalar(select(func.count()).select_from(Commodity)) - before


def _insert_new_markets(conn: Connection, records: pd.DataFrame) -> int:
    """Existing markets keep their label (their source name is refreshed); new ones get the next neutral
    label in source-id order."""
    markets = records[["market_source_id", "market_source_name", "market_country_code", "market_region",
                       "market_type"]]
    markets = markets.drop_duplicates("market_source_id")
    existing = {sid: name for sid, name in conn.execute(select(Market.source_market_id, Market.source_name))}
    renamed = markets[markets.market_source_id.isin(existing)
                      & (markets.market_source_name != markets.market_source_id.map(existing))]
    if not renamed.empty:
        conn.execute(
            Market.__table__.update().where(Market.source_market_id == bindparam("sid"))
            .values(source_name=bindparam("name")),
            [{"sid": r.market_source_id, "name": r.market_source_name} for r in renamed.itertuples(index=False)],
        )
    new = markets[~markets.market_source_id.isin(existing)]
    if new.empty:
        return 0
    new = new.assign(_order=new.market_source_id.str.extract(r"(\d+)$")[0].astype(float)).sort_values(
        ["_order", "market_source_id"])
    start = conn.scalar(select(func.count()).select_from(Market))
    conn.execute(insert(Market), [
        {
            "id": uuid.uuid4(),
            "display_label": neutral_market_label(start + i),
            "source_name": r.market_source_name,
            "source_market_id": r.market_source_id,
            "source_country_code": r.market_country_code,
            "region_label": r.market_region,
            "market_type": r.market_type,
        }
        for i, r in enumerate(new.itertuples(index=False))
    ])
    return len(new)


def _copy_to_staging(conn: Connection, records: pd.DataFrame) -> None:
    conn.execute(text("""
        CREATE TEMP TABLE staging_prices (
            commodity_code_system text, commodity_source_code text, market_source_id text, period_start date, frequency text,
            price numeric(18, 4), currency text, currency_scope text, unit text, price_type text,
            record_type text, source_flag text
        ) ON COMMIT DROP
    """))
    raw = conn.connection.driver_connection  # psycopg connection, same transaction
    with raw.cursor() as cursor:
        with cursor.copy(f"COPY staging_prices ({', '.join(_STAGING_COLUMNS)}) FROM STDIN") as copy:
            for values in records[_STAGING_COLUMNS].itertuples(index=False, name=None):
                copy.write_row(tuple(None if pd.isna(v) else v for v in values))


_UPSERT_PRICES = text("""
    WITH upserted AS (
        INSERT INTO price_records AS p (
            dataset_id, commodity_id, market_id, period_start, frequency, price, currency,
            currency_scope, unit, price_type, record_type, source_flag
        )
        SELECT :dataset_id, c.id, m.id, s.period_start, s.frequency, s.price, s.currency,
               s.currency_scope, s.unit, s.price_type, s.record_type, s.source_flag
        FROM staging_prices s
        JOIN commodities c ON c.source_code_system = s.commodity_code_system
                          AND c.source_code = s.commodity_source_code
        JOIN markets m ON m.source_market_id = s.market_source_id
        ON CONFLICT ON CONSTRAINT uq_price_records_observation DO UPDATE
            SET price = EXCLUDED.price,
                currency_scope = EXCLUDED.currency_scope,
                record_type = EXCLUDED.record_type,
                source_flag = EXCLUDED.source_flag
            WHERE (p.price, p.currency_scope, p.record_type, p.source_flag)
                  IS DISTINCT FROM (EXCLUDED.price, EXCLUDED.currency_scope, EXCLUDED.record_type, EXCLUDED.source_flag)
        RETURNING (xmax = 0) AS inserted
    )
    SELECT count(*) FILTER (WHERE inserted), count(*) FILTER (WHERE NOT inserted) FROM upserted
""")


def load(conn: Connection, dataset_id: uuid.UUID, records: pd.DataFrame) -> LoadResult:
    if records.empty:
        return LoadResult(0, 0, 0, 0, 0)
    commodities_added = _upsert_commodities(conn, records)
    markets_added = _insert_new_markets(conn, records)
    _copy_to_staging(conn, records)
    inserted, updated = conn.execute(
        _UPSERT_PRICES, {"dataset_id": dataset_id}
    ).one()
    return LoadResult(
        inserted=inserted,
        updated=updated,
        unchanged=len(records) - inserted - updated,
        commodities_added=commodities_added,
        markets_added=markets_added,
    )
