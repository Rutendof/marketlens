import uuid
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.models.enums import Frequency
from app.repositories import catalog, prices
from app.schemas.catalog import CommodityOut, MarketOut
from app.schemas.prices import PriceHistoryOut, SourceOut
from app.services.price_history import build_series, notes_for

router = APIRouter(prefix="/api/prices", tags=["prices"])

Db = Annotated[Session, Depends(get_db)]


@router.get("/history", response_model=PriceHistoryOut)
def price_history(
    db: Db,
    commodity_id: uuid.UUID,
    market_id: uuid.UUID,
    frequency: Frequency | None = None,
    currency: Annotated[str | None, Query(pattern=r"^[A-Z]{3}$")] = None,
    start: date | None = None,
    end: date | None = None,
):
    """Price history for one commodity in one market, split into comparable series."""
    if start and end and start > end:
        raise HTTPException(status_code=422, detail="start must be on or before end")
    commodity = catalog.get_commodity(db, commodity_id)
    market = catalog.get_market(db, market_id)
    if commodity is None or market is None:
        raise HTTPException(status_code=404, detail="Commodity or market not found")

    rows = prices.price_history(db, commodity_id=commodity_id, market_id=market_id, frequency=frequency,
                                currency=currency, start=start, end=end)
    series = build_series(rows)
    datasets = prices.datasets_by_id(db, {r.dataset_id for r in rows})
    return PriceHistoryOut(
        commodity=CommodityOut.model_validate(commodity),
        market=MarketOut.from_model(market),
        series=series,
        sources=[SourceOut.model_validate(d, from_attributes=True) for d in datasets],
        notes=notes_for(series) if series else [],
    )
