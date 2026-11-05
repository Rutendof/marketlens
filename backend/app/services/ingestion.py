"""Orchestrates one file import: duplicate check, transform, quality report, load, logging.

The load and its quality report are written in one transaction, so a failure leaves existing records
untouched. The import log is written in separate transactions so a failure is recorded even though
the load rolled back.
"""
import logging
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from types import ModuleType

from sqlalchemy import Engine, insert, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.models import DataImportLog, DataQualityReport, Dataset
from app.models.enums import ImportStatus, ValidationStatus
from app.pipeline import faostat, loader, quality, wfp
from app.pipeline.base import SchemaError, SourceFile
from app.schemas.datasets import UNEXPECTED_ERROR_PREFIX

log = logging.getLogger(__name__)


class QualityGateError(ValueError):
    """Too many rows failed validation for the file to be trusted."""


@dataclass
class ImportOutcome:
    import_log_id: uuid.UUID
    status: ImportStatus
    message: str
    rows_read: int = 0
    inserted: int = 0
    updated: int = 0
    unchanged: int = 0
    rejected: int = 0
    excluded: int = 0
    validation_status: ValidationStatus | None = None


def _now() -> datetime:
    return datetime.now(UTC)


def _ensure_dataset(engine: Engine, source: ModuleType, accessed: datetime,
                    last_modified: datetime | None) -> uuid.UUID:
    """`source` is an adapter module (app.pipeline.faostat, app.pipeline.wfp) with its provenance constants."""
    values = {
        "source_url": source.SOURCE_URL,
        "licence": source.LICENCE,
        "attribution": source.attribution((last_modified or accessed).year, f"{accessed.day} {accessed:%B %Y}"),
        "description": source.DESCRIPTION,
    }
    stmt = pg_insert(Dataset).values(
        id=uuid.uuid4(), source_name=source.SOURCE_NAME, dataset_name=source.DATASET_NAME, **values)
    stmt = stmt.on_conflict_do_update(index_elements=["source_name", "dataset_name"], set_=values)
    with engine.begin() as conn:
        return conn.scalar(stmt.returning(Dataset.id))


def _start_log(engine: Engine, dataset_id: uuid.UUID, path: Path, sha256: str) -> tuple[uuid.UUID, bool]:
    """Returns the new log id and whether this exact file was already imported successfully."""
    with engine.begin() as conn:
        already = conn.scalar(select(DataImportLog.id).where(
            DataImportLog.dataset_id == dataset_id,
            DataImportLog.file_sha256 == sha256,
            DataImportLog.status == ImportStatus.SUCCEEDED.value,
        ).limit(1)) is not None
        log_id = conn.scalar(insert(DataImportLog).values(
            id=uuid.uuid4(), dataset_id=dataset_id, file_name=path.name, file_sha256=sha256,
            status=ImportStatus.RUNNING.value, records_processed=0, records_inserted=0,
            records_updated=0, records_rejected=0,
        ).returning(DataImportLog.id))
    return log_id, already


def _finish_log(engine: Engine, log_id: uuid.UUID, status: ImportStatus, **values) -> None:
    with engine.begin() as conn:
        conn.execute(update(DataImportLog).where(DataImportLog.id == log_id).values(
            status=status.value, completed_at=_now(), **values))


def import_faostat(engine: Engine, path: Path, **kwargs) -> ImportOutcome:
    """Import a FAOSTAT Producer Prices CSV."""
    return import_file(engine, faostat, path, **kwargs)


def import_wfp(engine: Engine, path: Path, **kwargs) -> ImportOutcome:
    """Import one yearly WFP Global Food Prices CSV from HDX."""
    return import_file(engine, wfp, path, **kwargs)


def import_file(engine: Engine, adapter: ModuleType, path: Path, *, force: bool = False,
                downloaded_at: datetime | None = None,
                source_last_modified: datetime | None = None,
                max_rejected_share: float = quality.MAX_REJECTED_SHARE) -> ImportOutcome:
    """Import one file with `adapter`. Re-importing the same file is skipped unless `force`."""
    source = SourceFile.from_path(path)
    downloaded_at = downloaded_at or _now()
    dataset_id = _ensure_dataset(engine, adapter, downloaded_at, source_last_modified)
    log_id, already_imported = _start_log(engine, dataset_id, path, source.sha256)

    if already_imported and not force:
        message = f"This file (sha256 {source.sha256[:12]}...) was already imported. Use --force to re-run."
        _finish_log(engine, log_id, ImportStatus.SKIPPED, error_message=message)
        return ImportOutcome(log_id, ImportStatus.SKIPPED, message)

    try:
        result = adapter.transform(adapter.read_raw(path))
        report = quality.build_report(result, max_rejected_share)
        if report.validation_status is ValidationStatus.FAILED:
            data = report.report_data
            raise QualityGateError(
                f"{data['rows_rejected']} of {data['rows_read'] - data['rows_excluded']} in-scope rows were "
                f"rejected (limit {max_rejected_share:.0%})")
        with engine.begin() as conn:
            loaded = loader.load(conn, dataset_id, result.records)
            conn.execute(insert(DataQualityReport).values(
                id=uuid.uuid4(), dataset_id=dataset_id, import_log_id=log_id,
                missing_values=report.missing_values, duplicate_records=report.duplicate_records,
                invalid_prices=report.invalid_prices, validation_status=report.validation_status.value,
                report_data={**report.report_data, "load": vars(loaded)},
            ))
            conn.execute(update(Dataset).where(Dataset.id == dataset_id).values(
                file_name=path.name, downloaded_at=downloaded_at,
                source_last_modified=source_last_modified, imported_at=_now()))
    except (SchemaError, QualityGateError) as exc:
        _finish_log(engine, log_id, ImportStatus.FAILED, error_message=str(exc))
        return ImportOutcome(log_id, ImportStatus.FAILED, str(exc))
    except Exception as exc:
        log.exception("Import %s failed", log_id)
        _finish_log(engine, log_id, ImportStatus.FAILED, error_message=f"{UNEXPECTED_ERROR_PREFIX} ({type(exc).__name__}): {exc}")
        raise

    _finish_log(engine, log_id, ImportStatus.SUCCEEDED, records_processed=result.rows_read,
                records_inserted=loaded.inserted, records_updated=loaded.updated,
                records_rejected=len(result.rejected))
    return ImportOutcome(
        import_log_id=log_id, status=ImportStatus.SUCCEEDED, message="Import succeeded",
        rows_read=result.rows_read, inserted=loaded.inserted, updated=loaded.updated,
        unchanged=loaded.unchanged, rejected=len(result.rejected), excluded=len(result.excluded),
        validation_status=report.validation_status,
    )
