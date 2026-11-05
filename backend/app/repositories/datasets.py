import uuid
from collections.abc import Sequence

from sqlalchemy import Row, distinct, extract, func, select
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.orm import Session

from app.models import Commodity, DataImportLog, DataQualityReport, Dataset, Market, PriceRecord
from app.models.enums import ImportStatus


def table_counts(db: Session) -> dict:
    return {
        "datasets": db.scalar(select(func.count()).select_from(Dataset)) or 0,
        "commodities": db.scalar(select(func.count()).select_from(Commodity)) or 0,
        "markets": db.scalar(select(func.count()).select_from(Market)) or 0,
        "commodities_by_code_system": {system: n for system, n in db.execute(
            select(Commodity.source_code_system, func.count()).group_by(Commodity.source_code_system))},
        "markets_by_type": {kind: n for kind, n in db.execute(
            select(Market.market_type, func.count()).group_by(Market.market_type))},
    }


def record_breakdown(db: Session) -> Sequence[Row]:
    """One scan of price_records, grouped finely enough to derive every overview figure."""
    year = extract("year", PriceRecord.period_start).label("year")
    usd = (PriceRecord.currency == "USD").label("usd")
    stmt = (
        select(Dataset.dataset_name, PriceRecord.price_type, PriceRecord.frequency, usd,
               PriceRecord.currency_scope, PriceRecord.record_type, year,
               func.count().label("records"), func.min(PriceRecord.period_start).label("first"),
               func.max(PriceRecord.period_start).label("last"))
        .join(Dataset, Dataset.id == PriceRecord.dataset_id)
        .group_by(Dataset.dataset_name, PriceRecord.price_type, PriceRecord.frequency, usd,
                  PriceRecord.currency_scope, PriceRecord.record_type, year)
    )
    return db.execute(stmt).all()


def list_datasets(db: Session) -> Sequence[Dataset]:
    return db.scalars(select(Dataset).order_by(Dataset.source_name, Dataset.dataset_name)).all()


def get_dataset(db: Session, dataset_id: uuid.UUID) -> Dataset | None:
    return db.get(Dataset, dataset_id)


def dataset_stats(db: Session, dataset_ids: Sequence[uuid.UUID]) -> dict[uuid.UUID, Row]:
    if not dataset_ids:
        return {}
    stmt = (
        select(PriceRecord.dataset_id, func.count().label("records"),
               func.count(distinct(PriceRecord.commodity_id)).label("commodities"),
               func.count(distinct(PriceRecord.market_id)).label("markets"),
               func.min(PriceRecord.period_start).label("first_period"),
               func.max(PriceRecord.period_start).label("last_period"))
        .where(PriceRecord.dataset_id.in_(dataset_ids))
        .group_by(PriceRecord.dataset_id)
    )
    return {row.dataset_id: row for row in db.execute(stmt)}


ImportRow = tuple[DataImportLog, DataQualityReport | None]


def _imports():
    return (
        select(DataImportLog, DataQualityReport)
        .outerjoin(DataQualityReport, DataQualityReport.import_log_id == DataImportLog.id)
        .order_by(DataImportLog.started_at.desc(), DataImportLog.id)
    )


def imports_for(db: Session, dataset_id: uuid.UUID, limit: int) -> list[ImportRow]:
    rows = db.execute(_imports().where(DataImportLog.dataset_id == dataset_id).limit(limit)).all()
    return [(log, report) for log, report in rows]


def count_imports(db: Session, dataset_id: uuid.UUID) -> int:
    return db.scalar(select(func.count()).where(DataImportLog.dataset_id == dataset_id)) or 0


def latest_imports(db: Session, dataset_ids: Sequence[uuid.UUID]) -> dict[uuid.UUID, ImportRow]:
    """Most recent import attempt per dataset, whatever its status."""
    if not dataset_ids:
        return {}
    stmt = (
        _imports().where(DataImportLog.dataset_id.in_(dataset_ids))
        .order_by(None)
        .order_by(DataImportLog.dataset_id, DataImportLog.started_at.desc(), DataImportLog.id)
        .ext(distinct_on(DataImportLog.dataset_id))
    )
    return {log.dataset_id: (log, report) for log, report in db.execute(stmt)}


def last_successful_import(db: Session) -> tuple[DataImportLog, DataQualityReport | None, Dataset] | None:
    """The import that produced the data currently loaded. Skipped re-runs and failures are left out."""
    stmt = (
        _imports().add_columns(Dataset).join(Dataset, Dataset.id == DataImportLog.dataset_id)
        .where(DataImportLog.status == ImportStatus.SUCCEEDED.value).limit(1)
    )
    row = db.execute(stmt).first()
    return (row[0], row[1], row[2]) if row else None


def get_import(db: Session, import_id: uuid.UUID) -> ImportRow | None:
    row = db.execute(_imports().where(DataImportLog.id == import_id)).first()
    return (row[0], row[1]) if row else None
