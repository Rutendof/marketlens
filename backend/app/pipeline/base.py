"""Source-independent pipeline types.

Every source adapter turns a raw file into a `TransformResult`: a frame of canonical price records
plus frames of rows it rejected (invalid data) or excluded (valid but out of scope by design).
"""
import hashlib
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path

import pandas as pd

# Columns every adapter must produce, in this order.
CANONICAL_COLUMNS = [
    "commodity_code_system",
    "commodity_source_code",
    "commodity_name",
    "commodity_category",
    "market_source_id",
    "market_source_name",
    "market_country_code",
    "market_region",
    "market_type",
    "period_start",
    "frequency",
    "price",
    "currency",
    "currency_scope",
    "unit",
    "price_type",
    "record_type",
    "source_flag",
    "source_row",
]


class RejectReason(StrEnum):
    MISSING_PRICE = "missing_price"
    UNPARSEABLE_PRICE = "unparseable_price"
    NON_POSITIVE_PRICE = "non_positive_price"
    INVALID_PERIOD = "invalid_period"
    UNKNOWN_FLAG = "unknown_flag"
    UNKNOWN_PRICE_TYPE = "unknown_price_type"
    MISSING_CURRENCY = "missing_currency"
    DUPLICATE = "duplicate"


class ExcludeReason(StrEnum):
    UNSUPPORTED_ELEMENT = "unsupported_element"
    AGGREGATE_ITEM = "aggregate_item"
    NON_FOOD = "non_food"


class SchemaError(ValueError):
    """The file does not have the structure the adapter expects. Nothing is imported."""


@dataclass
class TransformResult:
    records: pd.DataFrame
    # Each has the source row number and a `reason` column.
    rejected: pd.DataFrame
    excluded: pd.DataFrame
    rows_read: int
    missing_values: dict[str, int] = field(default_factory=dict)


@dataclass(frozen=True)
class SourceFile:
    path: Path
    sha256: str
    size_bytes: int

    @classmethod
    def from_path(cls, path: Path) -> "SourceFile":
        digest = hashlib.sha256()
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1 << 20), b""):
                digest.update(chunk)
        return cls(path=path, sha256=digest.hexdigest(), size_bytes=path.stat().st_size)
