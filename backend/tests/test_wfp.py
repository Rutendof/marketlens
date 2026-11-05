from decimal import Decimal

import pytest
from sqlalchemy import func, select

from app.models import Commodity, Dataset, Market, PriceRecord
from app.models.enums import ImportStatus, ValidationStatus
from app.pipeline import wfp
from app.pipeline.base import SchemaError
from app.services import ingestion
from tests.factories import WFP_HEADER, wfp_row, wfp_sample_rows, write_wfp_file
from tests.test_ingestion import import_faostat

LOOSE_GATE = 0.6  # the sample is deliberately dirty: 7 of 12 in-scope rows are invalid


def transform_rows(tmp_path, rows, **kwargs):
    return wfp.transform(wfp.read_raw(write_wfp_file(tmp_path / "wfp.csv", rows, **kwargs)))


def test_transform_keeps_valid_food_rows_and_adds_usd_conversions(tmp_path):
    result = transform_rows(tmp_path, wfp_sample_rows())

    observed = result.records[result.records.record_type == "observed"]
    converted = result.records[result.records.record_type == "converted"]
    assert result.rows_read == 13
    assert len(observed) == 5
    # Not for the row without usdprice, nor for the row already priced in USD.
    assert len(converted) == 3
    assert set(converted.currency) == {"USD"}
    assert (result.excluded.reason == "non_food").sum() == 1


def test_transform_maps_fields(tmp_path):
    first = transform_rows(tmp_path, [wfp_row()]).records.iloc[0]

    assert first.commodity_code_system == "WFP"
    assert first.commodity_source_code == "51"
    assert first.commodity_category == "Cereals and tubers"
    assert first.market_source_id == "wfp:5001"
    assert first.market_type == "city"
    assert first.market_country_code == "TST"
    assert first.market_region == "Northreach"
    assert str(first.period_start) == "2026-03-01"
    assert (first.frequency, first.currency, first.currency_scope) == ("monthly", "TSD", "iso")
    assert (first.unit, first.price_type, first.source_flag) == ("KG", "retail", "A")


def test_transform_flags_and_blank_region(tmp_path):
    records = transform_rows(tmp_path, wfp_sample_rows()).records
    observed = records[records.record_type == "observed"]
    assert set(observed.source_flag) == {"A", "G", "AG"}
    assert observed[observed.market_source_id == "wfp:5002"].market_region.isna().all()


def test_transform_rejects_with_reasons_and_file_rows(tmp_path):
    rejected = transform_rows(tmp_path, wfp_sample_rows()).rejected

    assert sorted(rejected.reason) == sorted([
        "non_positive_price", "unparseable_price", "invalid_period", "unknown_flag", "unknown_price_type",
        "missing_currency", "duplicate",
    ])
    # File rows: header is line 1, so the 7th data row (price 0) is line 8.
    assert rejected.set_index("reason").loc["non_positive_price", "source_row"] == 8


def test_read_raw_drops_hxl_tag_row_and_keeps_file_rows(tmp_path):
    result = transform_rows(tmp_path, [wfp_row(price="0")], hxl_row=True)
    assert result.rows_read == 1
    assert result.rejected.source_row.tolist() == [3]


def test_missing_column_is_a_schema_error(tmp_path):
    with pytest.raises(SchemaError, match="usdprice"):
        transform_rows(tmp_path, [wfp_row()[:-1]], header=WFP_HEADER[:-1])


def count(engine, model, *where) -> int:
    with engine.connect() as conn:
        return conn.scalar(select(func.count()).select_from(model).where(*where))


def test_import_loads_city_markets_alongside_faostat(db_engine, tmp_path):
    from tests.factories import sample_rows, write_file
    import_faostat(db_engine, write_file(tmp_path / "faostat.csv", sample_rows()))

    outcome = ingestion.import_wfp(db_engine, write_wfp_file(tmp_path / "wfp.csv", wfp_sample_rows()),
                                   max_rejected_share=LOOSE_GATE)

    assert outcome.status is ImportStatus.SUCCEEDED
    assert outcome.validation_status is ValidationStatus.PASSED_WITH_WARNINGS
    assert (outcome.inserted, outcome.rejected, outcome.excluded) == (8, 7, 1)
    assert count(db_engine, Dataset) == 2
    assert count(db_engine, Market, Market.market_type == "city") == 3
    assert count(db_engine, Commodity, Commodity.source_code_system == "WFP") == 2
    assert count(db_engine, Commodity, Commodity.source_code_system == "CPC") == 2
    with db_engine.connect() as conn:
        market = conn.execute(select(Market).where(Market.source_market_id == "wfp:5001")).one()
        assert (market.source_name, market.region_label, market.source_country_code) == (
            "Port Testa", "Northreach", "TST")
        usd = conn.scalar(select(PriceRecord.price).join(Market).where(
            Market.source_market_id == "wfp:5001", PriceRecord.record_type == "converted",
            PriceRecord.unit == "KG", PriceRecord.period_start == func.date("2026-03-01")))
        assert usd == Decimal("0.95")


def test_reimport_is_skipped_and_forced_reimport_changes_nothing(db_engine, tmp_path):
    path = write_wfp_file(tmp_path / "wfp.csv", wfp_sample_rows())
    ingestion.import_wfp(db_engine, path, max_rejected_share=LOOSE_GATE)

    assert ingestion.import_wfp(db_engine, path, max_rejected_share=LOOSE_GATE).status is ImportStatus.SKIPPED
    forced = ingestion.import_wfp(db_engine, path, force=True, max_rejected_share=LOOSE_GATE)
    assert (forced.inserted, forced.updated, forced.unchanged) == (0, 0, 8)


def test_default_quality_gate_fails_dirty_file(db_engine, tmp_path):
    outcome = ingestion.import_wfp(db_engine, write_wfp_file(tmp_path / "wfp.csv", wfp_sample_rows()))
    assert outcome.status is ImportStatus.FAILED
    assert count(db_engine, PriceRecord) == 0


def test_overview_separates_sources_and_comparability(db_engine, client, tmp_path):
    ingestion.import_wfp(db_engine, write_wfp_file(tmp_path / "wfp.csv", wfp_sample_rows()),
                         max_rejected_share=LOOSE_GATE)
    body = client.get("/api/overview").json()

    assert body["markets_by_type"] == {"producer": 2, "city": 3}
    assert body["commodities_by_code_system"] == {"CPC": 2, "WFP": 2}
    wfp_types = {(s["price_type"], s["currency"]): s for s in body["series_types"]
                 if s["dataset_name"] == wfp.DATASET_NAME}
    # Retail in USD mixes one row published in USD (Dollartown) with WFP conversions: still labelled converted.
    assert wfp_types[("retail", "usd")]["comparability"] == "converted"
    assert wfp_types[("wholesale", "usd")]["comparability"] == "converted"
    assert wfp_types[("retail", "local")]["comparability"] == "within_country"
    assert body["records_by_record_type"]["converted"] == 3


def test_history_labels_wfp_conversion_and_national_currency(db_engine, client, tmp_path):
    ingestion.import_wfp(db_engine, write_wfp_file(tmp_path / "wfp.csv", wfp_sample_rows()),
                         max_rejected_share=LOOSE_GATE)
    market = client.get("/api/markets/search", params={"q": "Port Testa"}).json()["items"][0]
    commodity = next(c for c in client.get("/api/commodities", params={"code_system": "WFP"}).json()["items"]
                     if c["name"] == "Maize (white)")

    body = client.get("/api/prices/history", params={"commodity_id": commodity["id"], "market_id": market["id"]}).json()
    by_key = {s["key"]: s for s in body["series"]}

    assert list(by_key)[0] == "retail:USD/KG:monthly"  # US dollars first
    assert "WFP's conversion" in by_key["retail:USD/KG:monthly"]["note"]
    assert "national currency" in by_key["retail:TSD/KG:monthly"]["note"]
    assert {s["price_type"] for s in body["series"]} == {"retail", "wholesale"}
