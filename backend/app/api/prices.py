import uuid
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.models.enums import Frequency
from app.repositories import catalog, prices
from app.schemas.catalog import CommodityOut, MarketOut
from app.repositories.catalog import REFERENCE_SERIES
from app.schemas.catalog import ReferenceSeries
from app.schemas.prices import ComparisonOut, PriceHistoryOut, SourceOut
from app.services.comparison import compare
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


MAX_COMPARED_MARKETS = 5


@router.get("/compare", response_model=ComparisonOut)
def compare_markets(
    db: Db,
    commodity_id: uuid.UUID,
    market_id: Annotated[list[uuid.UUID], Query(min_length=1)],
):
    """One commodity in up to five markets, on the one series that is comparable between markets (USD per
    tonne, annual). Markets without it are listed with the reason."""
    if len(market_id) > MAX_COMPARED_MARKETS:
        raise HTTPException(status_code=422, detail=f"Compare at most {MAX_COMPARED_MARKETS} markets at a time")
    if len(set(market_id)) != len(market_id):
        raise HTTPException(status_code=422, detail="Each market can only be compared once")
    commodity = catalog.get_commodity(db, commodity_id)
    markets = [catalog.get_market(db, m) for m in market_id]
    if commodity is None or any(m is None for m in markets):
        raise HTTPException(status_code=404, detail="Commodity or market not found")

    compared, period, dataset_ids = compare(db, commodity_id, markets)
    notes = ["Historical records from a public dataset. They are not current prices."]
    if any(c.series and c.series.estimated_points for c in compared):
        notes.insert(0, "Some values are estimates rather than reported observations; they are marked as such.")
    return ComparisonOut(
        commodity=CommodityOut.model_validate(commodity),
        reference_series=ReferenceSeries(**REFERENCE_SERIES),
        markets=compared,
        common_period=period,
        sources=[SourceOut.model_validate(d, from_attributes=True) for d in prices.datasets_by_id(db, dataset_ids)],
        notes=notes,
    )
