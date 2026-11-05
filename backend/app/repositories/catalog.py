import unicodedata
import uuid
from collections.abc import Sequence

from sqlalchemy import Row, Select, distinct, exists, func, select, text
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.orm import Session

from app.models import Commodity, Market, PriceRecord


def name_key(name: str) -> str:
    """Accent- and case-insensitive sort key, matching the database's ICU ordering closely enough for lists."""
    return "".join(c for c in unicodedata.normalize("NFKD", name) if not unicodedata.combining(c)).casefold()


def _escape_like(term: str) -> str:
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _page(db: Session, stmt: Select, limit: int, offset: int) -> tuple[Sequence, int]:
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery()))
    return db.scalars(stmt.limit(limit).offset(offset)).all(), total or 0


def list_commodities(db: Session, *, q: str | None, category: str | None, market_id: uuid.UUID | None,
                     limit: int, offset: int, code_system: str | None = None) -> tuple[Sequence[Commodity], int]:
    stmt = select(Commodity).order_by(Commodity.name)
    if code_system:
        stmt = stmt.where(Commodity.source_code_system == code_system)
    if q:
        stmt = stmt.where(Commodity.name.ilike(f"%{_escape_like(q)}%", escape="\\"))
    if category:
        stmt = stmt.where(Commodity.category == category)
    if market_id:
        stmt = stmt.where(exists().where(PriceRecord.commodity_id == Commodity.id,
                                         PriceRecord.market_id == market_id))
    return _page(db, stmt, limit, offset)


def commodity_categories(db: Session, code_system: str | None = None) -> list[tuple[str, int]]:
    stmt = select(Commodity.category, func.count()).group_by(Commodity.category).order_by(Commodity.category)
    if code_system:
        stmt = stmt.where(Commodity.source_code_system == code_system)
    return [(category, count) for category, count in db.execute(stmt)]


def get_commodity(db: Session, commodity_id: uuid.UUID) -> Commodity | None:
    return db.get(Commodity, commodity_id)


def _market_order():
    # ICU collation sorts letters with accents alongside their base letter ("Côte d'Ivoire" after "Costa Rica").
    return (Market.source_name.collate("und-x-icu"),)


def list_markets(db: Session, *, q: str | None, market_type: str | None, commodity_id: uuid.UUID | None,
                 limit: int, offset: int) -> tuple[Sequence[Market], int]:
    stmt = select(Market).order_by(*_market_order())
    if q:
        stmt = stmt.where(Market.source_name.ilike(f"%{_escape_like(q)}%", escape="\\"))
    if market_type:
        stmt = stmt.where(Market.market_type == market_type)
    if commodity_id:
        stmt = stmt.where(exists().where(PriceRecord.market_id == Market.id,
                                         PriceRecord.commodity_id == commodity_id))
    return _page(db, stmt, limit, offset)


def get_market(db: Session, market_id: uuid.UUID) -> Market | None:
    return db.get(Market, market_id)


# The one series whose prices mean the same thing in every market (FAOSTAT's USD producer price).
# Explorers compare markets on this series only; local-currency series stay within their own market.
REFERENCE_SERIES = {"currency": "USD", "unit": "tonne", "price_type": "producer", "frequency": "annual"}


def _coverage(db: Session, *, filter_column, group_column, value: uuid.UUID) -> tuple[list[Row], dict]:
    """Per-`group_column` coverage of records where `filter_column == value`, plus each group's latest
    reference-series price."""
    coverage = db.execute(
        select(group_column.label("key"), func.count().label("records"),
               func.min(PriceRecord.period_start).label("first_period"),
               func.max(PriceRecord.period_start).label("last_period"),
               func.array_agg(distinct(PriceRecord.frequency)).label("frequencies"))
        .where(filter_column == value)
        .group_by(group_column)
    ).all()
    reference = select(group_column.label("key"), PriceRecord.period_start, PriceRecord.price).where(
        filter_column == value, *(getattr(PriceRecord, k) == v for k, v in REFERENCE_SERIES.items()))
    latest = db.execute(
        reference.order_by(group_column, PriceRecord.period_start.desc()).ext(distinct_on(group_column))
    ).all()
    return list(coverage), {row.key: row for row in latest}


def markets_for_commodity(db: Session, commodity_id: uuid.UUID) -> list[tuple[Market, Row, Row | None]]:
    coverage, latest = _coverage(db, filter_column=PriceRecord.commodity_id,
                                 group_column=PriceRecord.market_id, value=commodity_id)
    markets = {m.id: m for m in db.scalars(select(Market).where(Market.id.in_([r.key for r in coverage])))}
    rows = [(markets[r.key], r, latest.get(r.key)) for r in coverage]
    return sorted(rows, key=lambda t: name_key(t[0].source_name))


def commodities_for_market(db: Session, market_id: uuid.UUID) -> list[tuple[Commodity, Row, Row | None]]:
    coverage, latest = _coverage(db, filter_column=PriceRecord.market_id,
                                 group_column=PriceRecord.commodity_id, value=market_id)
    commodities = {c.id: c for c in db.scalars(select(Commodity).where(Commodity.id.in_([r.key for r in coverage])))}
    rows = [(commodities[r.key], r, latest.get(r.key)) for r in coverage]
    return sorted(rows, key=lambda t: (t[0].category, t[0].name))


# A year counts as "well reported" for a commodity when at least this many markets report it. Data for the
# newest year often arrives from only a few markets first, and a median over two prices says little.
MIN_REFERENCE_MARKETS = 3

_REFERENCE_CTES = """
WITH ref AS (
    SELECT commodity_id, market_id, EXTRACT(YEAR FROM period_start)::int AS y, price
    FROM price_records
    WHERE currency = :currency AND unit = :unit AND price_type = :price_type AND frequency = :frequency
),
per_year AS (SELECT commodity_id, y, count(*) AS n FROM ref GROUP BY commodity_id, y),
ref_year AS (
    SELECT commodity_id, COALESCE(MAX(y) FILTER (WHERE n >= :min_markets), MAX(y)) AS y
    FROM per_year GROUP BY commodity_id
)
"""

TREND_YEARS = 10

_TREND_SQL = text(_REFERENCE_CTES + """
SELECT r.commodity_id, r.y AS year, count(*) AS markets,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY r.price) AS median_price
FROM ref r
JOIN ref_year y ON y.commodity_id = r.commodity_id AND r.y BETWEEN y.y - :trend_years AND y.y
GROUP BY r.commodity_id, r.y
HAVING count(*) >= :min_markets
ORDER BY r.commodity_id, r.y
""")

_SUMMARY_SQL = text(_REFERENCE_CTES + """,
cur AS (SELECT r.* FROM ref r JOIN ref_year y ON y.commodity_id = r.commodity_id AND r.y = y.y),
price AS (
    SELECT commodity_id, count(*) AS markets, percentile_cont(0.5) WITHIN GROUP (ORDER BY price) AS median
    FROM cur GROUP BY commodity_id
),
change AS (
    -- Only markets that reported in both years, so a change in which markets report doesn't move the figure.
    SELECT c.commodity_id, count(*) AS markets,
           percentile_cont(0.5) WITHIN GROUP (ORDER BY c.price / p.price - 1) AS median_change
    FROM cur c
    JOIN ref p ON p.commodity_id = c.commodity_id AND p.market_id = c.market_id AND p.y = c.y - 1
    GROUP BY c.commodity_id
)
SELECT y.commodity_id, y.y AS year, price.markets AS price_markets, price.median AS median_price,
       change.markets AS change_markets, change.median_change
FROM ref_year y
JOIN price ON price.commodity_id = y.commodity_id
LEFT JOIN change ON change.commodity_id = y.commodity_id
""")


def commodity_trends(db: Session) -> dict[uuid.UUID, list[Row]]:
    """Median reference price per year over the last TREND_YEARS before each commodity's reference year, keeping
    only years at least MIN_REFERENCE_MARKETS markets reported (the same rule as the headline figure)."""
    trends: dict[uuid.UUID, list[Row]] = {}
    params = {**REFERENCE_SERIES, "min_markets": MIN_REFERENCE_MARKETS, "trend_years": TREND_YEARS}
    for row in db.execute(_TREND_SQL, params):
        trends.setdefault(row.commodity_id, []).append(row)
    return trends


def commodity_summaries(db: Session) -> list[tuple[Commodity, Row, Row | None]]:
    """Every commodity with its coverage and, where it has a reference series, the median reference price
    across markets in its latest well-reported year and the median same-market change from the year before."""
    coverage = db.execute(
        select(PriceRecord.commodity_id.label("key"), func.count().label("records"),
               func.count(distinct(PriceRecord.market_id)).label("markets"),
               func.min(PriceRecord.period_start).label("first_period"),
               func.max(PriceRecord.period_start).label("last_period"))
        .group_by(PriceRecord.commodity_id)
    ).all()
    reference = {row.commodity_id: row for row in db.execute(
        _SUMMARY_SQL, {**REFERENCE_SERIES, "min_markets": MIN_REFERENCE_MARKETS})}
    commodities = {c.id: c for c in db.scalars(select(Commodity))}
    rows = [(commodities[c.key], c, reference.get(c.key)) for c in coverage]
    return sorted(rows, key=lambda t: (t[0].category, t[0].name))
