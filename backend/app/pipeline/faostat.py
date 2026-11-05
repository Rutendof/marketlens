"""Adapter for FAOSTAT Producer Prices (bulk "Normalized" CSV).

See docs/data_sources.md for the profiling that motivates each rule here.
"""
from pathlib import Path

import numpy as np
import pandas as pd

from app.models.enums import CurrencyScope, Frequency, MarketType, PriceType, RecordType
from app.pipeline.base import CANONICAL_COLUMNS, ExcludeReason, RejectReason, SchemaError, TransformResult

SOURCE_NAME = "Food and Agriculture Organization of the United Nations (FAO)"
DATASET_NAME = "FAOSTAT: Producer Prices"
SOURCE_URL = "https://www.fao.org/faostat/en/#data/PP"
LICENCE = "CC-BY-4.0"
COMMODITY_CODE_SYSTEM = "CPC"
DESCRIPTION = (
    "National agricultural producer prices per tonne, annual from 1991 and monthly (local currency only) "
    "from 2010."
)


def attribution(year_of_update: int, accessed_on: str) -> str:
    """Citation in the format required by FAO's database terms of use."""
    return (
        f"FAO. {year_of_update}. {DATASET_NAME}. Accessed on {accessed_on}. {SOURCE_URL}. Licence: {LICENCE}."
    )


REQUIRED_COLUMNS = [
    "Area Code",
    "Area Code (M49)",
    "Area",
    "Item Code (CPC)",
    "Item",
    "Element Code",
    "Year",
    "Months Code",
    "Value",
    "Flag",
]

# Element code -> (currency, currency scope). The price index (5539) is not a price and is excluded.
PRICE_ELEMENTS = {
    "5530": ("LCU", CurrencyScope.LOCAL),
    "5531": ("SLC", CurrencyScope.LOCAL),
    "5532": ("USD", CurrencyScope.ISO),
}
ANNUAL_MONTHS_CODE = 7021
FIRST_MONTH_CODE = 7001  # January; December is 7012

FLAG_RECORD_TYPE = {
    "A": RecordType.OBSERVED,  # official value
    "X": RecordType.OBSERVED,  # value from external organisation
    "B": RecordType.OBSERVED,  # time-series break (still an observation)
    "E": RecordType.ESTIMATED,
    "I": RecordType.ESTIMATED,  # imputed by a receiving agency
}

# CPC group (first three digits) -> category. Codes starting with "F" are FAOSTAT aggregates.
CPC_CATEGORIES = {
    "011": "Cereals",
    "012": "Vegetables",
    "013": "Fruits and nuts",
    "014": "Oilseeds and oleaginous fruits",
    "015": "Roots and tubers",
    "016": "Spices and stimulant crops",
    "017": "Pulses",
    "018": "Sugar crops",
    "019": "Fibres and other crops",
    "022": "Milk",
    "023": "Eggs",
    "029": "Other animal products",
    "032": "Forest products",
    "211": "Meat",
    "216": "Vegetable oils and fats",
    "261": "Fibres and other crops",
}
OTHER_CATEGORY = "Other"


def read_raw(path: Path) -> pd.DataFrame:
    """Read every column as text so no value is silently coerced before validation.

    Current bulk files are UTF-8; older releases were latin-1. A strict UTF-8 read fails on latin-1
    bytes, so trying UTF-8 first can't mis-decode either kind (the reverse order silently can).
    """
    try:
        return pd.read_csv(path, encoding="utf-8", dtype=str, keep_default_na=False)
    except UnicodeDecodeError:
        return pd.read_csv(path, encoding="latin-1", dtype=str, keep_default_na=False)


def validate_structure(raw: pd.DataFrame) -> None:
    missing = [column for column in REQUIRED_COLUMNS if column not in raw.columns]
    if missing:
        raise SchemaError(f"Missing required columns: {', '.join(missing)}")
    if raw.empty:
        raise SchemaError("File contains no data rows")


def _strip_quote(series: pd.Series) -> pd.Series:
    # FAOSTAT prefixes code columns with an apostrophe so spreadsheets keep leading zeros.
    return series.str.strip().str.lstrip("'")


def transform(raw: pd.DataFrame) -> TransformResult:
    validate_structure(raw)
    df = raw[REQUIRED_COLUMNS].copy()
    df["source_row"] = np.arange(2, len(df) + 2)  # 1-based, after the header line

    missing_values = {column: int((df[column].str.strip() == "").sum()) for column in REQUIRED_COLUMNS}

    df["cpc"] = _strip_quote(df["Item Code (CPC)"])
    excluded_parts = []

    out_of_scope = ~df["Element Code"].isin(PRICE_ELEMENTS)
    excluded_parts.append(df.loc[out_of_scope].assign(reason=ExcludeReason.UNSUPPORTED_ELEMENT.value))
    df = df.loc[~out_of_scope]

    aggregate = df["cpc"].str.startswith("F")
    excluded_parts.append(df.loc[aggregate].assign(reason=ExcludeReason.AGGREGATE_ITEM.value))
    df = df.loc[~aggregate]

    reasons = pd.Series(pd.NA, index=df.index, dtype="object")

    def reject(mask: pd.Series, reason: RejectReason) -> None:
        reasons[mask & reasons.isna()] = reason.value

    value_text = df["Value"].str.strip()
    price = pd.to_numeric(value_text, errors="coerce")
    reject(value_text == "", RejectReason.MISSING_PRICE)
    reject(price.isna(), RejectReason.UNPARSEABLE_PRICE)
    reject(price <= 0, RejectReason.NON_POSITIVE_PRICE)

    year = pd.to_numeric(df["Year"], errors="coerce")
    months_code = pd.to_numeric(df["Months Code"], errors="coerce")
    is_annual = months_code == ANNUAL_MONTHS_CODE
    month = months_code - FIRST_MONTH_CODE + 1
    valid_month = is_annual | month.between(1, 12)
    reject(year.isna() | ~year.between(1900, 2100) | ~valid_month, RejectReason.INVALID_PERIOD)

    flag = df["Flag"].str.strip()
    reject(~flag.isin(FLAG_RECORD_TYPE), RejectReason.UNKNOWN_FLAG)

    rejected = df.loc[reasons.notna()].assign(reason=reasons[reasons.notna()])
    ok = reasons.isna()
    df, price, year, month, is_annual, flag = (s[ok] for s in (df, price, year, month, is_annual, flag))

    currency = df["Element Code"].map(lambda code: PRICE_ELEMENTS[code][0])
    records = pd.DataFrame(
        {
            "commodity_code_system": COMMODITY_CODE_SYSTEM,
            "commodity_source_code": df["cpc"],
            "commodity_name": df["Item"].str.strip(),
            "commodity_category": df["cpc"].str[:3].map(CPC_CATEGORIES).fillna(OTHER_CATEGORY),
            "market_source_id": "faostat:" + df["Area Code"].str.strip(),
            "market_source_name": df["Area"].str.strip(),
            "market_country_code": _strip_quote(df["Area Code (M49)"]),
            "market_region": None,
            "market_type": MarketType.PRODUCER.value,
            "period_start": pd.to_datetime(
                pd.DataFrame({"year": year.astype(int), "month": month.where(~is_annual, 1).astype(int), "day": 1})
            ).dt.date,
            "frequency": np.where(is_annual, Frequency.ANNUAL.value, Frequency.MONTHLY.value),
            "price": price.round(4),
            "currency": currency,
            "currency_scope": df["Element Code"].map(lambda code: PRICE_ELEMENTS[code][1].value),
            "unit": "tonne",
            "price_type": PriceType.PRODUCER.value,
            "record_type": flag.map(lambda f: FLAG_RECORD_TYPE[f].value),
            "source_flag": flag,
            "source_row": df["source_row"],
        },
        columns=CANONICAL_COLUMNS,
    )

    key = ["commodity_source_code", "market_source_id", "currency", "frequency", "period_start"]
    duplicated = records.duplicated(key, keep="first")
    if duplicated.any():
        dupes = df.loc[duplicated].assign(reason=RejectReason.DUPLICATE.value)
        rejected = pd.concat([rejected, dupes])
        records = records.loc[~duplicated]

    return TransformResult(
        records=records.reset_index(drop=True),
        rejected=rejected.reset_index(drop=True),
        excluded=pd.concat(excluded_parts).reset_index(drop=True),
        rows_read=len(raw),
        missing_values=missing_values,
    )
