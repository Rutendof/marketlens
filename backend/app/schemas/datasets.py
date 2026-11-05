import uuid
from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel

from app.models import DataImportLog, DataQualityReport

UNEXPECTED_ERROR_PREFIX = "Unexpected error"

# Keys of a stored quality report that are safe to publish. Reports only hold counts and source row
# numbers (never row contents), but listing the keys keeps anything added later private by default.
PUBLIC_REPORT_KEYS = (
    "rows_read", "rows_valid", "rows_rejected", "rows_excluded", "rejected_share", "max_rejected_share",
    "rejected_by_reason", "excluded_by_reason", "missing_values_by_column", "valid_by_series_type",
    "valid_by_record_type", "period_range", "rejected_sample", "load",
)


def public_message(message: str | None) -> str | None:
    """Unexpected failures can quote internal database values, so only their type is shown."""
    if message and message.startswith(UNEXPECTED_ERROR_PREFIX):
        return message.split(":", 1)[0] + ". Details are in the server log."
    return message


class QualitySummary(BaseModel):
    validation_status: str
    rows_read: int
    rows_valid: int
    rows_rejected: int
    rows_excluded: int
    rejected_share: float
    max_rejected_share: float

    @classmethod
    def from_model(cls, report: DataQualityReport) -> "QualitySummary":
        data = report.report_data
        return cls(validation_status=report.validation_status, rows_read=data["rows_read"],
                   rows_valid=data["rows_valid"], rows_rejected=data["rows_rejected"],
                   rows_excluded=data["rows_excluded"], rejected_share=data["rejected_share"],
                   max_rejected_share=data["max_rejected_share"])


class ImportOut(BaseModel):
    id: uuid.UUID
    file_name: str
    file_sha256: str
    status: str
    started_at: datetime
    completed_at: datetime | None
    records_processed: int
    records_inserted: int
    records_updated: int
    records_rejected: int
    message: str | None
    quality: QualitySummary | None

    @classmethod
    def from_model(cls, log: DataImportLog, report: DataQualityReport | None) -> "ImportOut":
        return cls(id=log.id, file_name=log.file_name, file_sha256=log.file_sha256, status=log.status,
                   started_at=log.started_at, completed_at=log.completed_at,
                   records_processed=log.records_processed, records_inserted=log.records_inserted,
                   records_updated=log.records_updated, records_rejected=log.records_rejected,
                   message=public_message(log.error_message),
                   quality=QualitySummary.from_model(report) if report else None)


class ImportDetail(ImportOut):
    dataset_id: uuid.UUID
    dataset_name: str
    report: dict[str, Any] | None

    @classmethod
    def from_parts(cls, log: DataImportLog, report: DataQualityReport | None, dataset_name: str) -> "ImportDetail":
        base = ImportOut.from_model(log, report)
        published = {k: report.report_data[k] for k in PUBLIC_REPORT_KEYS if k in report.report_data} if report else None
        return cls(**base.model_dump(), dataset_id=log.dataset_id, dataset_name=dataset_name, report=published)


class DatasetOut(BaseModel):
    id: uuid.UUID
    dataset_name: str
    source_name: str
    source_url: str
    licence: str
    attribution: str
    description: str | None
    file_name: str | None
    source_last_modified: datetime | None
    downloaded_at: datetime | None
    imported_at: datetime | None
    records: int
    commodities: int
    markets: int
    first_period: date | None
    last_period: date | None
    latest_import: ImportOut | None


class DatasetDetail(DatasetOut):
    imports: list[ImportOut]
    imports_total: int


class SeriesTypeCount(BaseModel):
    """Records of one dataset, price type and frequency, in US dollars or in local currency.

    `comparability` says how far the prices can be compared:
    - `across_countries`: US dollars as published by the source
    - `converted`: US dollars converted by the source from a local price (WFP)
    - `within_country`: a national currency (e.g. KES), comparable between markets of one country
    - `within_market`: FAOSTAT's "local currency unit", comparable only within the same market
    """
    dataset_name: str
    price_type: str
    frequency: str
    currency: Literal["usd", "local"]
    comparability: Literal["across_countries", "converted", "within_country", "within_market"]
    records: int
    first_period: date
    last_period: date


class YearCount(BaseModel):
    year: int
    annual: int
    monthly: int


class LatestImport(ImportOut):
    dataset_id: uuid.UUID
    dataset_name: str


class OverviewOut(BaseModel):
    datasets: int
    commodities: int
    markets: int
    # e.g. {"CPC": 214, "WFP": 546}: each source names its products differently, so they are kept apart.
    commodities_by_code_system: dict[str, int]
    # e.g. {"producer": 182, "city": 2703}: countries (national prices) and town or city markets.
    markets_by_type: dict[str, int]
    records: int
    records_by_record_type: dict[str, int]
    series_types: list[SeriesTypeCount]
    records_by_year: list[YearCount]
    last_successful_import: LatestImport | None
