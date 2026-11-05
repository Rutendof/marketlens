import uuid
from datetime import date
from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict

T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    limit: int
    offset: int


class CommodityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    category: str


class CategoryCount(BaseModel):
    category: str
    commodities: int


class MarketOut(BaseModel):
    """Public view of a market. For FAOSTAT a market is a whole country, so `label` is the country name."""

    id: uuid.UUID
    label: str
    market_type: str
    region_label: str | None

    @classmethod
    def from_model(cls, market) -> "MarketOut":
        return cls(id=market.id, label=market.source_name, market_type=market.market_type,
                   region_label=market.region_label)


class ReferenceSeries(BaseModel):
    currency: str
    unit: str
    price_type: str
    frequency: str


class ReferencePrice(BaseModel):
    period: date
    price: float


class Coverage(BaseModel):
    records: int
    first_period: date
    last_period: date
    frequencies: list[str]
    # Latest value of the reference series, or null when this pair has no such series.
    latest_reference_price: ReferencePrice | None

    @classmethod
    def from_rows(cls, coverage, latest) -> "Coverage":
        return cls(records=coverage.records, first_period=coverage.first_period,
                   last_period=coverage.last_period, frequencies=sorted(coverage.frequencies),
                   latest_reference_price=ReferencePrice(period=latest.period_start, price=float(latest.price))
                   if latest else None)


class MarketCoverage(Coverage):
    market: MarketOut


class CommodityCoverage(Coverage):
    commodity: CommodityOut


class CommodityMarketsOut(BaseModel):
    commodity: CommodityOut
    reference_series: ReferenceSeries
    markets: list[MarketCoverage]


class MarketCommoditiesOut(BaseModel):
    market: MarketOut
    reference_series: ReferenceSeries
    commodities: list[CommodityCoverage]


class ReferenceSummary(BaseModel):
    year: int
    markets: int
    median_price: float


class ReferenceChange(BaseModel):
    from_year: int
    to_year: int
    markets: int
    median_change_pct: float


class TrendPoint(BaseModel):
    year: int
    median_price: float
    markets: int


class CommoditySummary(BaseModel):
    commodity: CommodityOut
    markets: int
    records: int
    first_period: date
    last_period: date
    # Median reference-series price across markets in the latest year at least `min_markets` report it.
    reference_price: ReferenceSummary | None
    # Median change from the year before, over markets reporting both years; null when too few do.
    reference_change: ReferenceChange | None
    # Median reference price per well-reported year, up to ten years before the reference year. Which countries
    # report varies a little from year to year, so this shows the general direction, not exact year-on-year moves.
    trend: list[TrendPoint]


class CommoditySummariesOut(BaseModel):
    reference_series: ReferenceSeries
    min_markets: int
    commodities: list[CommoditySummary]
