import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.models.enums import MarketType
from app.repositories import catalog
from app.schemas.catalog import CategoryCount, CommodityOut, MarketOut, Page

router = APIRouter(prefix="/api", tags=["catalog"])

Db = Annotated[Session, Depends(get_db)]
Limit = Annotated[int, Query(ge=1, le=500)]
Offset = Annotated[int, Query(ge=0)]
SearchTerm = Annotated[str, Query(min_length=1, max_length=100)]


@router.get("/commodities", response_model=Page[CommodityOut])
def list_commodities(db: Db, category: Annotated[str | None, Query(max_length=100)] = None,
                     market_id: uuid.UUID | None = None, limit: Limit = 100, offset: Offset = 0):
    items, total = catalog.list_commodities(db, q=None, category=category, market_id=market_id,
                                            limit=limit, offset=offset)
    return Page(items=[CommodityOut.model_validate(c) for c in items], total=total, limit=limit, offset=offset)


@router.get("/commodities/search", response_model=Page[CommodityOut])
def search_commodities(db: Db, q: SearchTerm, category: Annotated[str | None, Query(max_length=100)] = None,
                       limit: Limit = 20, offset: Offset = 0):
    items, total = catalog.list_commodities(db, q=q, category=category, market_id=None,
                                            limit=limit, offset=offset)
    return Page(items=[CommodityOut.model_validate(c) for c in items], total=total, limit=limit, offset=offset)


@router.get("/commodities/categories", response_model=list[CategoryCount])
def list_categories(db: Db):
    return [CategoryCount(category=c, commodities=n) for c, n in catalog.commodity_categories(db)]


@router.get("/commodities/{commodity_id}", response_model=CommodityOut)
def get_commodity(db: Db, commodity_id: uuid.UUID):
    commodity = catalog.get_commodity(db, commodity_id)
    if commodity is None:
        raise HTTPException(status_code=404, detail="Commodity not found")
    return commodity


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
