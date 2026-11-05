import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.models.enums import MarketType
from app.repositories import catalog
from app.schemas.catalog import (
    CategoryCount, CommodityCoverage, CommodityMarketsOut, CommodityOut, CommoditySummariesOut, CommoditySummary,
    Coverage, MarketCommoditiesOut, MarketCoverage, MarketOut, Page, ReferenceChange, ReferenceSeries,
    ReferenceSummary, TrendPoint,
)

router = APIRouter(prefix="/api", tags=["catalog"])

Db = Annotated[Session, Depends(get_db)]
Limit = Annotated[int, Query(ge=1, le=500)]
Offset = Annotated[int, Query(ge=0)]
SearchTerm = Annotated[str, Query(min_length=1, max_length=100)]
# Each source has its own product list: "CPC" (FAOSTAT) or "WFP". Omitted means every source.
CodeSystem = Annotated[str | None, Query(max_length=20)]


@router.get("/commodities", response_model=Page[CommodityOut])
def list_commodities(db: Db, category: Annotated[str | None, Query(max_length=100)] = None,
                     market_id: uuid.UUID | None = None, code_system: CodeSystem = None,
                     limit: Limit = 100, offset: Offset = 0):
    items, total = catalog.list_commodities(db, q=None, category=category, market_id=market_id,
                                            limit=limit, offset=offset, code_system=code_system)
    return Page(items=[CommodityOut.model_validate(c) for c in items], total=total, limit=limit, offset=offset)


@router.get("/commodities/search", response_model=Page[CommodityOut])
def search_commodities(db: Db, q: SearchTerm, category: Annotated[str | None, Query(max_length=100)] = None,
                       limit: Limit = 20, offset: Offset = 0):
    items, total = catalog.list_commodities(db, q=q, category=category, market_id=None,
                                            limit=limit, offset=offset)
    return Page(items=[CommodityOut.model_validate(c) for c in items], total=total, limit=limit, offset=offset)


@router.get("/commodities/categories", response_model=list[CategoryCount])
def list_categories(db: Db, code_system: CodeSystem = None):
    return [CategoryCount(category=c, commodities=n) for c, n in catalog.commodity_categories(db, code_system)]


@router.get("/commodities/summary", response_model=CommoditySummariesOut)
def commodity_summaries(db: Db, code_system: CodeSystem = None):
    """Every commodity with coverage and a cross-market USD summary, for the commodity gallery."""
    min_markets = catalog.MIN_REFERENCE_MARKETS
    trends = catalog.commodity_trends(db)
    items = []
    for commodity, cov, ref in catalog.commodity_summaries(db):
        if code_system and commodity.source_code_system != code_system:
            continue
        price = change = None
        if ref is not None:
            price = ReferenceSummary(year=ref.year, markets=ref.price_markets, median_price=ref.median_price)
            if ref.change_markets and ref.change_markets >= min_markets:
                change = ReferenceChange(from_year=ref.year - 1, to_year=ref.year, markets=ref.change_markets,
                                         median_change_pct=round(ref.median_change * 100, 2))
        items.append(CommoditySummary(
            commodity=CommodityOut.model_validate(commodity), markets=cov.markets, records=cov.records,
            first_period=cov.first_period, last_period=cov.last_period,
            reference_price=price, reference_change=change,
            trend=[TrendPoint(year=t.year, median_price=round(t.median_price, 2), markets=t.markets)
                   for t in trends.get(commodity.id, [])]))
    return CommoditySummariesOut(reference_series=ReferenceSeries(**catalog.REFERENCE_SERIES),
                                 min_markets=min_markets, commodities=items)


@router.get("/commodities/{commodity_id}", response_model=CommodityOut)
def get_commodity(db: Db, commodity_id: uuid.UUID):
    commodity = catalog.get_commodity(db, commodity_id)
    if commodity is None:
        raise HTTPException(status_code=404, detail="Commodity not found")
    return commodity


@router.get("/commodities/{commodity_id}/markets", response_model=CommodityMarketsOut)
def commodity_markets(db: Db, commodity_id: uuid.UUID):
    """Every market with prices for this commodity: coverage, and the latest comparable (USD) price."""
    commodity = catalog.get_commodity(db, commodity_id)
    if commodity is None:
        raise HTTPException(status_code=404, detail="Commodity not found")
    rows = catalog.markets_for_commodity(db, commodity_id)
    return CommodityMarketsOut(
        commodity=CommodityOut.model_validate(commodity),
        reference_series=ReferenceSeries(**catalog.REFERENCE_SERIES),
        markets=[MarketCoverage(market=MarketOut.from_model(m), **Coverage.from_rows(c, latest).model_dump())
                 for m, c, latest in rows],
    )


@router.get("/markets", response_model=Page[MarketOut])
def list_markets(db: Db, market_type: MarketType | None = None, commodity_id: uuid.UUID | None = None,
                 limit: Limit = 100, offset: Offset = 0):
    items, total = catalog.list_markets(db, q=None, market_type=market_type, commodity_id=commodity_id,
                                        limit=limit, offset=offset)
    return Page(items=[MarketOut.from_model(m) for m in items], total=total, limit=limit, offset=offset)


@router.get("/markets/search", response_model=Page[MarketOut])
def search_markets(db: Db, q: SearchTerm, market_type: MarketType | None = None,
                   limit: Limit = 20, offset: Offset = 0):
    items, total = catalog.list_markets(db, q=q, market_type=market_type, commodity_id=None,
                                        limit=limit, offset=offset)
    return Page(items=[MarketOut.from_model(m) for m in items], total=total, limit=limit, offset=offset)


@router.get("/markets/{market_id}", response_model=MarketOut)
def get_market(db: Db, market_id: uuid.UUID):
    market = catalog.get_market(db, market_id)
    if market is None:
        raise HTTPException(status_code=404, detail="Market not found")
    return MarketOut.from_model(market)


@router.get("/markets/{market_id}/commodities", response_model=MarketCommoditiesOut)
def market_commodities(db: Db, market_id: uuid.UUID):
    """Every commodity with prices in this market: coverage, and the latest comparable (USD) price."""
    market = catalog.get_market(db, market_id)
    if market is None:
        raise HTTPException(status_code=404, detail="Market not found")
    rows = catalog.commodities_for_market(db, market_id)
    return MarketCommoditiesOut(
        market=MarketOut.from_model(market),
        reference_series=ReferenceSeries(**catalog.REFERENCE_SERIES),
        commodities=[CommodityCoverage(commodity=CommodityOut.model_validate(c),
                                       **Coverage.from_rows(cov, latest).model_dump())
                     for c, cov, latest in rows],
    )
