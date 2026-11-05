"""Adapter for WFP Global Food Prices, the yearly CSVs published on HDX.

See docs/data_sources.md (section 2) for the profiling that motivates each rule here.
"""
from pathlib import Path

import numpy as np
import pandas as pd

from app.models.enums import CurrencyScope, Frequency, MarketType, PriceType, RecordType
from app.pipeline.base import CANONICAL_COLUMNS, ExcludeReason, RejectReason, SchemaError, TransformResult

SOURCE_NAME = "World Food Programme (WFP)"
DATASET_NAME = "Global - Food Prices"
SOURCE_URL = "https://data.humdata.org/dataset/global-wfp-food-prices"
LICENCE = "CC-BY-IGO"
COMMODITY_CODE_SYSTEM = "WFP"
DESCRIPTION = (
    "Monthly retail and wholesale food prices from town and city markets, in local currency, with WFP's "
    "conversion to US dollars."
)


def attribution(year_of_update: int, accessed_on: str) -> str:
    return (
        f"World Food Programme. {year_of_update}. {DATASET_NAME}. Humanitarian Data Exchange. "
        f"Accessed on {accessed_on}. {SOURCE_URL}. Licence: CC BY-IGO."
    )


REQUIRED_COLUMNS = [
    "countryiso3",
    "date",
    "admin1",
    "market",
    "market_id",
    "category",
    "commodity",
    "commodity_id",
    "unit",
    "priceflag",
    "pricetype",
    "currency",
    "price",
    "usdprice",
]

PRICE_TYPES = {"Retail": PriceType.RETAIL, "Wholesale": PriceType.WHOLESALE}

# priceflag -> short source flag. "aggregate" is WFP's monthly figure built from several collections; it is
# still an observed price, so it maps to observed like "actual".
FLAGS = {"actual": "A", "aggregate": "G", "actual,aggregate": "AG"}

# Fuel, soap, wages and exchange rates. Real prices, but MarketLens covers food.
NON_FOOD_CATEGORY = "non-food"
FILE_ROW = "_file_row"


def read_raw(path: Path) -> pd.DataFrame:
    """Every column as text so nothing is coerced before validation. Older HDX releases had an HXL tag row
    (`#country+code`, ...) under the header; it is dropped, keeping file row numbers for the report."""
    raw = pd.read_csv(path, encoding="utf-8", dtype=str, keep_default_na=False)
    raw[FILE_ROW] = np.arange(2, len(raw) + 2)  # 1-based, after the header line
    if len(raw) and raw.iloc[0].drop(FILE_ROW).str.startswith("#").all():
        raw = raw.iloc[1:].reset_index(drop=True)
    return raw


def validate_structure(raw: pd.DataFrame) -> None:
    missing = [column for column in REQUIRED_COLUMNS if column not in raw.columns]
    if missing:
        raise SchemaError(f"Missing required columns: {', '.join(missing)}")
    if raw.empty:
        raise SchemaError("File contains no data rows")


def _category(value: pd.Series) -> pd.Series:
    """`cereals and tubers` -> `Cereals and tubers`."""
    return value.str.strip().str.capitalize()


def transform(raw: pd.DataFrame) -> TransformResult:
    validate_structure(raw)
    df = raw[REQUIRED_COLUMNS].apply(lambda column: column.str.strip())
    df["source_row"] = raw[FILE_ROW].to_numpy() if FILE_ROW in raw else np.arange(2, len(df) + 2)
    rows_read = len(df)

    missing_values = {column: int((df[column] == "").sum()) for column in REQUIRED_COLUMNS}

    non_food = df["category"].str.lower() == NON_FOOD_CATEGORY
    excluded = df.loc[non_food].assign(reason=ExcludeReason.NON_FOOD.value)
    df = df.loc[~non_food]

    reasons = pd.Series(pd.NA, index=df.index, dtype="object")

    def reject(mask: pd.Series, reason: RejectReason) -> None:
        reasons[mask & reasons.isna()] = reason.value

    price = pd.to_numeric(df["price"], errors="coerce")
    reject(df["price"] == "", RejectReason.MISSING_PRICE)
    reject(price.isna(), RejectReason.UNPARSEABLE_PRICE)
    reject(price <= 0, RejectReason.NON_POSITIVE_PRICE)

    day = pd.to_datetime(df["date"], format="%Y-%m-%d", errors="coerce")
    reject(day.isna() | ~day.dt.year.between(1900, 2100), RejectReason.INVALID_PERIOD)

    reject(~df["priceflag"].isin(FLAGS), RejectReason.UNKNOWN_FLAG)
    reject(~df["pricetype"].isin(PRICE_TYPES), RejectReason.UNKNOWN_PRICE_TYPE)
    reject(df["currency"] == "", RejectReason.MISSING_CURRENCY)

    rejected = df.loc[reasons.notna()].assign(reason=reasons[reasons.notna()])
    ok = reasons.isna()
    df, price, day = df[ok], price[ok], day[ok]

    observed = pd.DataFrame(
        {
            "commodity_code_system": COMMODITY_CODE_SYSTEM,
            "commodity_source_code": df["commodity_id"],
            "commodity_name": df["commodity"],
            "commodity_category": _category(df["category"]),
            "market_source_id": "wfp:" + df["market_id"],
            "market_source_name": df["market"],
            "market_country_code": df["countryiso3"].str.upper(),
            "market_region": df["admin1"].replace("", None),
            "market_type": MarketType.CITY.value,
            "period_start": day.dt.to_period("M").dt.start_time.dt.date,
            "frequency": Frequency.MONTHLY.value,
            "price": price.round(4),
            "currency": df["currency"].str.upper(),
            "currency_scope": CurrencyScope.ISO.value,
            "unit": df["unit"],
            "price_type": df["pricetype"].map(lambda p: PRICE_TYPES[p].value),
            "record_type": RecordType.OBSERVED.value,
            "source_flag": df["priceflag"].map(FLAGS),
            "source_row": df["source_row"],
        },
        columns=CANONICAL_COLUMNS,
    )

    key = ["commodity_source_code", "market_source_id", "unit", "price_type", "currency", "period_start"]
    duplicated = observed.duplicated(key, keep="first")
    if duplicated.any():
        rejected = pd.concat([rejected, df.loc[duplicated].assign(reason=RejectReason.DUPLICATE.value)])
        observed, df = observed.loc[~duplicated], df.loc[~duplicated]

    # WFP's USD conversion, kept as a separate record. Not created when the price is already in USD, when
    # WFP gives no conversion, or when an observed USD price exists for the same key (observed wins).
    usd = pd.to_numeric(df["usdprice"], errors="coerce")
    convert = (observed["currency"] != "USD") & (usd > 0)
    converted = observed.loc[convert].assign(
        price=usd[convert].round(4),
        currency="USD",
        record_type=RecordType.CONVERTED.value,
    )
    converted = converted[~converted.set_index(key).index.isin(observed.set_index(key).index)]

    return TransformResult(
        records=pd.concat([observed, converted]).reset_index(drop=True),
        rejected=rejected.reset_index(drop=True),
        excluded=excluded.reset_index(drop=True),
        rows_read=rows_read,
        missing_values=missing_values,
    )
