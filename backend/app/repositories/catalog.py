import uuid
from collections.abc import Sequence

from sqlalchemy import Select, exists, func, select
from sqlalchemy.orm import Session

from app.models import Commodity, Market, PriceRecord


def _escape_like(term: str) -> str:
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _page(db: Session, stmt: Select, limit: int, offset: int) -> tuple[Sequence, int]:
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery()))
    return db.scalars(stmt.limit(limit).offset(offset)).all(), total or 0


def list_commodities(db: Session, *, q: str | None, category: str | None, market_id: uuid.UUID | None,
                     limit: int, offset: int) -> tuple[Sequence[Commodity], int]:
    stmt = select(Commodity).order_by(Commodity.name)
    if q:
        stmt = stmt.where(Commodity.name.ilike(f"%{_escape_like(q)}%", escape="\\"))
    if category:
        stmt = stmt.where(Commodity.category == category)
    if market_id:
        stmt = stmt.where(exists().where(PriceRecord.commodity_id == Commodity.id,
                                         PriceRecord.market_id == market_id))
    return _page(db, stmt, limit, offset)


def commodity_categories(db: Session) -> list[tuple[str, int]]:
    stmt = select(Commodity.category, func.count()).group_by(Commodity.category).order_by(Commodity.category)
    return [(category, count) for category, count in db.execute(stmt)]


def get_commodity(db: Session, commodity_id: uuid.UUID) -> Commodity | None:
    return db.get(Commodity, commodity_id)


def _market_order():
    # "Market B" before "Market AA": order by label length, then alphabetically.
    return func.length(Market.display_label), Market.display_label


def list_markets(db: Session, *, q: str | None, market_type: str | None, commodity_id: uuid.UUID | None,
                 limit: int, offset: int) -> tuple[Sequence[Market], int]:
    stmt = select(Market).order_by(*_market_order())
    if q:
        stmt = stmt.where(Market.display_label.ilike(f"%{_escape_like(q)}%", escape="\\"))
    if market_type:
        stmt = stmt.where(Market.market_type == market_type)
    if commodity_id:
        stmt = stmt.where(exists().where(PriceRecord.market_id == Market.id,
                                         PriceRecord.commodity_id == commodity_id))
    return _page(db, stmt, limit, offset)


def get_market(db: Session, market_id: uuid.UUID) -> Market | None:
    return db.get(Market, market_id)
