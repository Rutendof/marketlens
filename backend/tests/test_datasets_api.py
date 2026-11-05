from app.schemas.datasets import public_message
from app.services.ingestion import import_faostat
from tests.factories import sample_rows, write_file

# Quality reports and dataset pages describe files, not places, so they never list market names.
SOURCE_GEOGRAPHY = ("Testland", "Testa", "faostat:90")


def _catalog_ids(client):
    commodities = {c["name"]: c["id"] for c in client.get("/api/commodities").json()["items"]}
    markets = {m["label"]: m["id"] for m in client.get("/api/markets").json()["items"]}
    return commodities, markets


def test_overview_counts_and_coverage(client):
    body = client.get("/api/overview").json()
    assert (body["datasets"], body["commodities"], body["markets"], body["records"]) == (1, 2, 2, 7)
    assert body["records_by_record_type"] == {"estimated": 1, "observed": 6}
    assert (body["commodities_by_code_system"], body["markets_by_type"]) == ({"CPC": 2}, {"producer": 2})
    faostat = {"dataset_name": "FAOSTAT: Producer Prices", "price_type": "producer"}
    assert body["series_types"] == [
        {**faostat, "frequency": "annual", "currency": "local", "comparability": "within_market", "records": 2,
         "first_period": "2021-01-01", "last_period": "2021-01-01"},
        {**faostat, "frequency": "annual", "currency": "usd", "comparability": "across_countries", "records": 3,
         "first_period": "2020-01-01", "last_period": "2021-01-01"},
        {**faostat, "frequency": "monthly", "currency": "local", "comparability": "within_market", "records": 2,
         "first_period": "2021-01-01", "last_period": "2021-12-01"},
    ]
    assert body["records_by_year"] == [
        {"year": 2020, "annual": 1, "monthly": 0}, {"year": 2021, "annual": 4, "monthly": 2}]
    latest = body["last_successful_import"]
    assert latest["status"] == "succeeded" and latest["dataset_name"] == "FAOSTAT: Producer Prices"
    assert latest["quality"]["validation_status"] == "passed_with_warnings"
    assert latest["quality"]["rows_rejected"] == 6 and latest["quality"]["rows_excluded"] == 2


def test_overview_on_empty_database(db_engine, client):
    from sqlalchemy import text
    with db_engine.begin() as conn:
        conn.execute(text("TRUNCATE datasets, commodities, markets CASCADE"))
    body = client.get("/api/overview").json()
    assert body["records"] == 0 and body["series_types"] == [] and body["last_successful_import"] is None


def test_list_datasets(client):
    [dataset] = client.get("/api/datasets").json()
    assert dataset["records"] == 7
    assert (dataset["commodities"], dataset["markets"]) == (2, 2)
    assert (dataset["first_period"], dataset["last_period"]) == ("2020-01-01", "2021-12-01")
    assert dataset["licence"] == "CC-BY-4.0"
    assert dataset["latest_import"]["records_inserted"] == 7


def test_dataset_detail_lists_imports_newest_first(client, db_engine, tmp_path):
    import_faostat(db_engine, write_file(tmp_path / "sample.csv", sample_rows()), max_rejected_share=0.5)
    [dataset] = client.get("/api/datasets").json()
    body = client.get(f"/api/datasets/{dataset['id']}").json()
    assert body["imports_total"] == 2
    assert [i["status"] for i in body["imports"]] == ["skipped", "succeeded"]
    assert "already imported" in body["imports"][0]["message"]
    assert body["imports"][0]["quality"] is None
    assert body["latest_import"]["status"] == "skipped"
    # The overview reports what is loaded, so a skipped re-run doesn't replace the real import.
    assert client.get("/api/overview").json()["last_successful_import"]["status"] == "succeeded"
    assert len(client.get(f"/api/datasets/{dataset['id']}", params={"imports_limit": 1}).json()["imports"]) == 1


def test_import_detail_has_report_without_source_geography(client):
    [dataset] = client.get("/api/datasets").json()
    response = client.get(f"/api/imports/{dataset['latest_import']['id']}")
    body = response.json()
    assert body["dataset_name"] == "FAOSTAT: Producer Prices"
    assert body["report"]["rejected_by_reason"]["duplicate"] == 1
    assert body["report"]["load"]["inserted"] == 7
    assert all(set(sample) == {"source_row", "reason"} for sample in body["report"]["rejected_sample"])
    for text in (response.text, client.get("/api/datasets").text, client.get("/api/overview").text):
        assert not any(name in text for name in SOURCE_GEOGRAPHY)


def test_public_message_hides_unexpected_error_details():
    assert public_message("Unexpected error (IntegrityError): Key (x)=(faostat:901)") == (
        "Unexpected error (IntegrityError). Details are in the server log.")
    assert public_message("Missing required columns: Area") == "Missing required columns: Area"
    assert public_message(None) is None


def test_unknown_dataset_and_import_are_404(client):
    zero = "00000000-0000-0000-0000-000000000000"
    assert client.get(f"/api/datasets/{zero}").status_code == 404
    assert client.get(f"/api/imports/{zero}").status_code == 404


def test_markets_for_commodity(client):
    commodities, _ = _catalog_ids(client)
    body = client.get(f"/api/commodities/{commodities['Maize (corn)']}/markets").json()
    assert body["reference_series"] == {"currency": "USD", "unit": "tonne", "price_type": "producer",
                                        "frequency": "annual"}
    [row] = body["markets"]
    assert row["market"]["label"] == "Testland"
    assert row["records"] == 5
    assert row["frequencies"] == ["annual", "monthly"]
    assert row["latest_reference_price"] == {"period": "2021-01-01", "price": 275.0}


def test_commodities_for_market(client):
    _, markets = _catalog_ids(client)
    response = client.get(f"/api/markets/{markets['Ïsle Testa']}/commodities")
    [row] = response.json()["commodities"]
    assert row["commodity"]["name"] == "Tomatoes"
    assert (row["first_period"], row["last_period"]) == ("2021-01-01", "2021-01-01")
    assert row["latest_reference_price"] == {"period": "2021-01-01", "price": 410.0}
    assert response.json()["market"]["label"] == "Ïsle Testa"


def test_coverage_of_unknown_ids_is_404(client):
    zero = "00000000-0000-0000-0000-000000000000"
    assert client.get(f"/api/commodities/{zero}/markets").status_code == 404
    assert client.get(f"/api/markets/{zero}/commodities").status_code == 404
