import uuid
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
    """Public view of a market. Source geography is deliberately not exposed (country-neutral rule)."""

    id: uuid.UUID
    label: str
    market_type: str
    region_label: str | None

    @classmethod
    def from_model(cls, market) -> "MarketOut":
        return cls(id=market.id, label=market.display_label, market_type=market.market_type,
                   region_label=market.region_label)
