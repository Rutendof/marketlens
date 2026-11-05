from decimal import Decimal

import pytest
from sqlalchemy import func, select

from app.models import Commodity, DataImportLog, DataQualityReport, Dataset, Market, PriceRecord
from app.models.enums import ImportStatus, ValidationStatus
from app.services import ingestion
from tests.factories import row, sample_rows, write_file

# The sample file is deliberately dirty (6 of 13 in-scope rows invalid) to cover every rejection
# path, so most tests loosen the quality gate. The default gate is tested on its own below.
LOOSE_GATE = 0.5


def import_faostat(engine, path, **kwargs):
    kwargs.setdefault("max_rejected_share", LOOSE_GATE)
    return ingestion.import_faostat(engine, path, **kwargs)


def count(engine, model) -> int:
    with engine.connect() as conn:
        return conn.scalar(select(func.count()).select_from(model))


@pytest.fixture
def sample_file(tmp_path):
    return write_file(tmp_path / "sample.csv", sample_rows())


def test_first_import_loads_valid_rows(db_engine, sample_file):
    outcome = import_faostat(db_engine, sample_file)

    assert outcome.status is ImportStatus.SUCCEEDED
    assert (outcome.inserted, outcome.updated, outcome.rejected, outcome.excluded) == (7, 0, 6, 2)
    assert outcome.validation_status is ValidationStatus.PASSED_WITH_WARNINGS
    assert count(db_engine, PriceRecord) == 7
    assert count(db_engine, Commodity) == 2
    assert count(db_engine, Dataset) == 1


def test_markets_get_neutral_labels_and_keep_source_names(db_engine, sample_file):
    import_faostat(db_engine, sample_file)
    with db_engine.connect() as conn:
        markets = conn.execute(select(Market.display_label, Market.source_name).order_by(Market.display_label)).all()
    assert markets == [("Market A", "Testland"), ("Market B", "Ïsle Testa")]


def test_same_file_is_skipped(db_engine, sample_file):
    import_faostat(db_engine, sample_file)
    second = import_faostat(db_engine, sample_file)

    assert second.status is ImportStatus.SKIPPED
    assert count(db_engine, PriceRecord) == 7


def test_forced_reimport_changes_nothing(db_engine, sample_file):
    import_faostat(db_engine, sample_file)
    again = import_faostat(db_engine, sample_file, force=True)

    assert again.status is ImportStatus.SUCCEEDED
    assert (again.inserted, again.updated, again.unchanged) == (0, 0, 7)


def test_revised_file_updates_changed_rows_and_adds_new(db_engine, tmp_path, sample_file):
    import_faostat(db_engine, sample_file)
    revised = sample_rows()
    revised[0] = row(element="5532", year=2020, value="260.0")  # revised value
    revised.append(row(element="5532", year=2022, value="300.0"))  # new year
    outcome = import_faostat(db_engine, write_file(tmp_path / "revised.csv", revised))

    assert (outcome.inserted, outcome.updated) == (1, 1)
    with db_engine.connect() as conn:
        prices = conn.scalars(select(PriceRecord.price).where(PriceRecord.currency == "USD")
                              .order_by(PriceRecord.period_start)).all()
    assert Decimal("260.0") in prices and Decimal("250.5") not in prices
    # labels are stable across imports
    assert count(db_engine, Market) == 2


def test_quality_report_is_stored(db_engine, sample_file):
    outcome = import_faostat(db_engine, sample_file)
    with db_engine.connect() as conn:
        report = conn.execute(select(DataQualityReport).where(
            DataQualityReport.import_log_id == outcome.import_log_id)).one()
    assert report.invalid_prices == 3
    assert report.duplicate_records == 1
    assert report.report_data["rejected_by_reason"]["unknown_flag"] == 1
    assert report.report_data["load"]["inserted"] == 7


def test_quality_report_never_contains_source_place_names(db_engine, sample_file):
    outcome = import_faostat(db_engine, sample_file)
    with db_engine.connect() as conn:
        data = conn.scalar(select(DataQualityReport.report_data).where(
            DataQualityReport.import_log_id == outcome.import_log_id))
    assert "Testland" not in str(data) and "Testa" not in str(data)


def test_schema_error_fails_cleanly_and_is_logged(db_engine, tmp_path, sample_file):
    import_faostat(db_engine, sample_file)
    bad = tmp_path / "bad.csv"
    bad.write_text("Area,Item,Value\nX,Y,1\n", encoding="latin-1")
    outcome = import_faostat(db_engine, bad)

    assert outcome.status is ImportStatus.FAILED
    assert "Missing required columns" in outcome.message
    assert count(db_engine, PriceRecord) == 7  # existing data untouched
    with db_engine.connect() as conn:
        statuses = conn.scalars(select(DataImportLog.status).order_by(DataImportLog.started_at)).all()
    assert statuses == ["succeeded", "failed"]


def test_mostly_invalid_file_fails_quality_gate(db_engine, tmp_path):
    rows = [row(year=y, value="0") for y in range(2000, 2010)] + [row(year=2020)]
    outcome = ingestion.import_faostat(db_engine, write_file(tmp_path / "junk.csv", rows))

    assert outcome.status is ImportStatus.FAILED
    assert "rejected" in outcome.message
    assert count(db_engine, PriceRecord) == 0


def test_default_gate_rejects_the_dirty_sample(db_engine, sample_file):
    outcome = ingestion.import_faostat(db_engine, sample_file)
    assert outcome.status is ImportStatus.FAILED
    assert "limit 5%" in outcome.message


def test_forced_reimport_repairs_names_stored_with_the_wrong_encoding(db_engine, tmp_path):
    path = write_file(tmp_path / "utf8.csv", [row(area="902", item="671", element="5532", value="300")],
                      encoding="utf-8")
    ingestion.import_faostat(db_engine, path)
    with db_engine.begin() as conn:  # what the latin-1 reader used to store
        conn.execute(Commodity.__table__.update().values(name="MatÃ© leaves"))
        conn.execute(Market.__table__.update().values(source_name="Ãsle Testa"))

    ingestion.import_faostat(db_engine, path, force=True)
    with db_engine.connect() as conn:
        assert conn.scalar(select(Commodity.name)) == "Maté leaves"
        assert conn.scalar(select(Market.source_name)) == "Ïsle Testa"
        assert conn.scalar(select(Market.display_label)) == "Market A"  # the public label never changes
