from datetime import date

from pydantic import BaseModel

from app.schemas.catalog import CommodityOut, MarketOut


class PricePoint(BaseModel):
    period: date
    price: float
    record_type: str


class SeriesStats(BaseModel):
    count: int
    mean: float
    median: float
    min: float
    max: float
    first: float
    last: float
    change_pct: float | None


class PriceSeries(BaseModel):
    """One comparable series: every point shares currency, unit, price type and frequency."""

    key: str
    currency: str
    currency_scope: str
    unit: str
    price_type: str
    frequency: str
    points: list[PricePoint]
    stats: SeriesStats
    estimated_points: int


class SourceOut(BaseModel):
    dataset_name: str
    source_name: str
    source_url: str
    licence: str
    attribution: str


class PriceHistoryOut(BaseModel):
    commodity: CommodityOut
    market: MarketOut
    series: list[PriceSeries]
    sources: list[SourceOut]
    notes: list[str]
