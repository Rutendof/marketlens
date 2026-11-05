import uuid
from collections import defaultdict
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.models import Dataset
from app.models.enums import CurrencyScope, RecordType
from app.repositories import datasets as repo
from app.schemas.datasets import (
    DatasetDetail, DatasetOut, ImportDetail, ImportOut, LatestImport, OverviewOut, SeriesTypeCount, YearCount,
)

router = APIRouter(prefix="/api", tags=["datasets"])

Db = Annotated[Session, Depends(get_db)]


@router.get("/overview", response_model=OverviewOut)
def overview(db: Db):
    """Headline figures for the whole database: what is loaded, how far it reaches, and when it was loaded."""
    rows = repo.record_breakdown(db)
    by_record_type: dict[str, int] = defaultdict(int)
    by_series: dict[tuple, dict] = {}
    by_year: dict[int, dict[str, int]] = defaultdict(lambda: {"annual": 0, "monthly": 0})
    for row in rows:
        by_record_type[row.record_type] += row.records
        by_year[int(row.year)][row.frequency] += row.records
        currency = "usd" if row.usd else "local"
        key = (row.dataset_name, row.price_type, row.frequency, currency)
        entry = by_series.setdefault(key, {
            "dataset_name": row.dataset_name, "price_type": row.price_type, "frequency": row.frequency,
            "currency": currency, "records": 0, "converted": 0, "local_scope": False,
            "first_period": row.first, "last_period": row.last})
        entry["records"] += row.records
        entry["converted"] += row.records if row.record_type == RecordType.CONVERTED else 0
        entry["local_scope"] |= row.currency_scope == CurrencyScope.LOCAL
        entry["first_period"] = min(entry["first_period"], row.first)
        entry["last_period"] = max(entry["last_period"], row.last)

    latest = repo.last_successful_import(db)
    return OverviewOut(
        **repo.table_counts(db),
        records=sum(by_record_type.values()),
        records_by_record_type=dict(sorted(by_record_type.items())),
        series_types=[_series_type(v) for _, v in sorted(by_series.items())],
        records_by_year=[YearCount(year=y, **counts) for y, counts in sorted(by_year.items())],
        last_successful_import=LatestImport(**ImportOut.from_model(latest[0], latest[1]).model_dump(),
                                   dataset_id=latest[2].id, dataset_name=latest[2].dataset_name)
        if latest else None,
    )


def _series_type(entry: dict) -> SeriesTypeCount:
    if entry["currency"] == "usd":
        # Any conversion in the group means it cannot be read as "published in USD".
        comparability = "converted" if entry["converted"] else "across_countries"
    else:
        comparability = "within_market" if entry["local_scope"] else "within_country"
    fields = {k: v for k, v in entry.items() if k not in ("converted", "local_scope")}
    return SeriesTypeCount(**fields, comparability=comparability)


def _dataset_out(dataset: Dataset, stats, latest) -> dict:
    return dict(
        id=dataset.id, dataset_name=dataset.dataset_name, source_name=dataset.source_name,
        source_url=dataset.source_url, licence=dataset.licence, attribution=dataset.attribution,
        description=dataset.description, file_name=dataset.file_name,
        source_last_modified=dataset.source_last_modified, downloaded_at=dataset.downloaded_at,
        imported_at=dataset.imported_at,
        records=stats.records if stats else 0, commodities=stats.commodities if stats else 0,
        markets=stats.markets if stats else 0, first_period=stats.first_period if stats else None,
        last_period=stats.last_period if stats else None,
        latest_import=ImportOut.from_model(*latest) if latest else None,
    )


@router.get("/datasets", response_model=list[DatasetOut])
def list_datasets(db: Db):
    datasets = repo.list_datasets(db)
    ids = [d.id for d in datasets]
    stats, latest = repo.dataset_stats(db, ids), repo.latest_imports(db, ids)
    return [DatasetOut(**_dataset_out(d, stats.get(d.id), latest.get(d.id))) for d in datasets]


@router.get("/datasets/{dataset_id}", response_model=DatasetDetail)
def get_dataset(db: Db, dataset_id: uuid.UUID, imports_limit: Annotated[int, Query(ge=1, le=200)] = 50):
    """One dataset with its import history, newest first."""
    dataset = repo.get_dataset(db, dataset_id)
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    imports = repo.imports_for(db, dataset_id, imports_limit)
    stats = repo.dataset_stats(db, [dataset_id]).get(dataset_id)
    return DatasetDetail(**_dataset_out(dataset, stats, imports[0] if imports else None),
                         imports=[ImportOut.from_model(log, report) for log, report in imports],
                         imports_total=repo.count_imports(db, dataset_id))


@router.get("/imports/{import_id}", response_model=ImportDetail)
def get_import(db: Db, import_id: uuid.UUID):
    """One import attempt with its full quality report."""
    found = repo.get_import(db, import_id)
    if found is None:
        raise HTTPException(status_code=404, detail="Import not found")
    log, report = found
    dataset = repo.get_dataset(db, log.dataset_id)
    return ImportDetail.from_parts(log, report, dataset.dataset_name)
