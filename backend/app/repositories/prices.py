import uuid
from collections.abc import Sequence
from datetime import date

from sqlalchemy import Row, select
from sqlalchemy.orm import Session

from app.models import Dataset, PriceRecord


def price_history(db: Session, *, commodity_id: uuid.UUID, market_id: uuid.UUID,
                  frequency: str | None = None, currency: str | None = None,
                  start: date | None = None, end: date | None = None) -> Sequence[Row]:
    stmt = (
        select(
            PriceRecord.period_start, PriceRecord.price, PriceRecord.currency, PriceRecord.currency_scope,
            PriceRecord.unit, PriceRecord.price_type, PriceRecord.frequency, PriceRecord.record_type,
            PriceRecord.dataset_id,
        )
        .where(PriceRecord.commodity_id == commodity_id, PriceRecord.market_id == market_id)
        .order_by(PriceRecord.period_start)
    )
    if frequency:
        stmt = stmt.where(PriceRecord.frequency == frequency)
    if currency:
        stmt = stmt.where(PriceRecord.currency == currency)
    if start:
        stmt = stmt.where(PriceRecord.period_start >= start)
    if end:
        stmt = stmt.where(PriceRecord.period_start <= end)
    return db.execute(stmt).all()


def datasets_by_id(db: Session, ids: set[uuid.UUID]) -> Sequence[Dataset]:
    if not ids:
        return []
    return db.scalars(select(Dataset).where(Dataset.id.in_(ids)).order_by(Dataset.dataset_name)).all()
