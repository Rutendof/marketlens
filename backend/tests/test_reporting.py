"""The reporting views (Power BI) over a database loaded with FAOSTAT and WFP samples."""
import pytest
from sqlalchemy import text

from app.services import ingestion
from tests.factories import sample_rows, wfp_row, wfp_sample_rows, write_file, write_wfp_file
from tests.test_ingestion import import_faostat


@pytest.fixture
def loaded(db_engine, tmp_path):
    import_faostat(db_engine, write_file(tmp_path / "faostat.csv", sample_rows()))
    ingestion.import_wfp(db_engine, write_wfp_file(tmp_path / "wfp.csv", wfp_sample_rows() + [wfp_row(market="5004")]),
                         max_rejected_share=0.6)
    return db_engine


def rows(engine, sql: str) -> list[dict]:
    with engine.connect() as conn:
        return [dict(r._mapping) for r in conn.execute(text(sql))]


def test_fact_price_has_every_record_with_its_series(loaded):
    total = rows(loaded, "SELECT count(*) AS n FROM price_records")[0]["n"]
    facts = rows(loaded, "SELECT * FROM reporting.fact_price")
    assert len(facts) == total
    usd = next(f for f in facts if f["record_type"] == "converted")
    assert usd["currency_kind"] == "US dollars"
    assert usd["series"].endswith("· USD/KG · monthly")


def test_dim_market_resolves_countries_for_both_sources(loaded):
    markets = {m["market_name"]: m for m in rows(loaded, "SELECT * FROM reporting.dim_market")}
    city = markets["Testmarket"]
    assert (city["market_type"], city["source"], city["country_iso3"], city["country_name"], city["region"]) == (
        "City market", "WFP", "KEN", "Kenya", "Nairobi")
    # Fictional FAOSTAT area: no ISO country, so the country name falls back to the market's own name.
    testland = markets["Testland"]
    assert (testland["market_type"], testland["source"], testland["country_iso3"], testland["country_name"]) == (
        "Country", "FAOSTAT", None, "Testland")


def test_dim_product_and_dataset_name_sources(loaded):
    assert {p["source"] for p in rows(loaded, "SELECT source FROM reporting.dim_product")} == {"FAOSTAT", "WFP"}
    assert {d["source"] for d in rows(loaded, "SELECT source FROM reporting.dim_dataset")} == {"FAOSTAT", "WFP"}


def test_dim_date_is_daily_and_covers_every_period(loaded):
    bounds = rows(loaded, """
        SELECT min(date) AS first, max(date) AS last, count(*) AS days, count(DISTINCT date) AS distinct_days
        FROM reporting.dim_date""")[0]
    assert bounds["days"] == bounds["distinct_days"] == (bounds["last"] - bounds["first"]).days + 1
    uncovered = rows(loaded, """
        SELECT count(*) AS n FROM reporting.fact_price f
        LEFT JOIN reporting.dim_date d ON d.date = f.period WHERE d.date IS NULL""")[0]["n"]
    assert uncovered == 0


def test_fact_import_carries_quality(loaded):
    imports = rows(loaded, "SELECT * FROM reporting.fact_import ORDER BY started_at")
    assert [i["status"] for i in imports] == ["succeeded", "succeeded"]
    assert imports[1]["rows_excluded"] == 1 and imports[1]["validation_status"] == "passed_with_warnings"


def test_countries_reference_is_seeded(db_engine):
    kenya = rows(db_engine, "SELECT * FROM countries WHERE iso3 = 'KEN'")
    assert kenya == [{"iso3": "KEN", "m49": "404", "name": "Kenya"}]
