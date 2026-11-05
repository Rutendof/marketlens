import json
from dataclasses import dataclass
from datetime import date
from typing import Any

import numpy as np

from app.models.enums import ValidationStatus
from app.pipeline.base import RejectReason, TransformResult

# Above this share of rejected rows, the file is treated as broken rather than slightly dirty.
MAX_REJECTED_SHARE = 0.05
SAMPLE_SIZE = 20


@dataclass
class QualityReport:
    missing_values: int
    duplicate_records: int
    invalid_prices: int
    validation_status: ValidationStatus
    report_data: dict[str, Any]


def build_report(result: TransformResult, max_rejected_share: float = MAX_REJECTED_SHARE) -> QualityReport:
    rejected_by_reason = result.rejected["reason"].value_counts().to_dict() if len(result.rejected) else {}
    excluded_by_reason = result.excluded["reason"].value_counts().to_dict() if len(result.excluded) else {}
    in_scope = result.rows_read - len(result.excluded)
    rejected_share = len(result.rejected) / in_scope if in_scope else 1.0

    if rejected_share > max_rejected_share or result.records.empty:
        status = ValidationStatus.FAILED
    elif len(result.rejected):
        status = ValidationStatus.PASSED_WITH_WARNINGS
    else:
        status = ValidationStatus.PASSED

    invalid_prices = sum(
        rejected_by_reason.get(reason.value, 0)
        for reason in (RejectReason.MISSING_PRICE, RejectReason.UNPARSEABLE_PRICE, RejectReason.NON_POSITIVE_PRICE)
    )
    records = result.records
    report_data: dict[str, Any] = {
        "rows_read": result.rows_read,
        "rows_valid": len(records),
        "rows_rejected": len(result.rejected),
        "rows_excluded": len(result.excluded),
        "rejected_share": round(rejected_share, 6),
        "max_rejected_share": max_rejected_share,
        "rejected_by_reason": rejected_by_reason,
        "excluded_by_reason": excluded_by_reason,
        "missing_values_by_column": result.missing_values,
        "valid_by_series_type": (
            records.groupby(["currency", "frequency"]).size().rename("rows").reset_index().to_dict("records")
            if len(records) else []
        ),
        "valid_by_record_type": records["record_type"].value_counts().to_dict() if len(records) else {},
        "period_range": (
            {"first": str(records["period_start"].min()), "last": str(records["period_start"].max())}
            if len(records) else None
        ),
        # Row numbers and reasons only: enough to find a row in the source file without copying its contents.
        "rejected_sample": result.rejected[["source_row", "reason"]].head(SAMPLE_SIZE).to_dict("records"),
    }
    return QualityReport(
        missing_values=int(sum(result.missing_values.values())),
        duplicate_records=int(rejected_by_reason.get(RejectReason.DUPLICATE.value, 0)),
        invalid_prices=int(invalid_prices),
        validation_status=status,
        report_data=_json_safe(report_data),
    )


def _json_safe(value: Any) -> Any:
    """pandas hands back numpy scalars, which JSONB serialisation rejects."""
    def default(obj: Any) -> Any:
        if isinstance(obj, np.integer):
            return int(obj)
        if isinstance(obj, np.floating):
            return float(obj)
        if isinstance(obj, date):
            return obj.isoformat()
        raise TypeError(f"Not JSON serialisable: {type(obj).__name__}")

    return json.loads(json.dumps(value, default=default))
