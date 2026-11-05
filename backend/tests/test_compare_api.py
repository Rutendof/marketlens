import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.core.db import get_db
from app.main import app
from app.services.ingestion import import_faostat
from tests.factories import row, write_file

USD, LCU = "5532", "5530"


@pytest.fixture
def client(db_engine, tmp_path):
    rows = [
        row(area="901", element=USD, year=2019, value="100"), row(area="901", element=USD, year=2020, value="110"),
        row(area="901", element=USD, year=2021, value="120"),
        row(area="902", element=USD, year=2020, value="200"), row(area="902", element=USD, year=2021, value="180"),
        row(area="902", element=USD, year=2022, value="190"),
        # Market C: local currency only, annual and monthly.
        row(area="903", element=LCU, year=2021, value="500"),
        row(area="903", element=LCU, year=2021, months=7001, value="480"),
    ]
    import_faostat(db_engine, write_file(tmp_path / "compare.csv", rows))
    Session = sessionmaker(bind=db_engine)

    def override():
        with Session() as session:
            yield session

    app.dependency_overrides[get_db] = override
    yield TestClient(app)
    app.dependency_overrides.clear()


def ids(client):
    commodity = client.get("/api/commodities").json()["items"][0]["id"]
    markets = {m["label"]: m["id"] for m in client.get("/api/markets").json()["items"]}
    return commodity, markets


def compare(client, *labels):
    commodity, markets = ids(client)
    return client.get("/api/prices/compare", params={"commodity_id": commodity,
                                                      "market_id": [markets[label] for label in labels]})


def test_compares_reference_series_over_the_shared_years(client):
    body = compare(client, "Testland", "Ïsle Testa").json()
    assert body["common_period"] == {"first": "2020-01-01", "last": "2021-01-01"}
    a, b = body["markets"]
    assert a["comparable"] and b["comparable"]
    assert [p["price"] for p in a["series"]["points"]] == [100.0, 110.0, 120.0]
    assert a["common_change_pct"] == pytest.approx(9.09, abs=0.01)
    assert b["common_change_pct"] == -10.0
    assert body["reference_series"]["currency"] == "USD"
    assert body["sources"][0]["licence"] == "CC-BY-4.0"


def test_market_without_reference_series_is_explained_not_dropped(client):
    body = compare(client, "Testland", "Testmoor").json()
    c = body["markets"][1]
    assert c["comparable"] is False and c["series"] is None
    assert "local currency" in c["reason"] and "can't be compared" in c["reason"]
    assert sorted(c["available_series"]) == ["annual local currency per tonne", "monthly local currency per tonne"]
    # Only one comparable market, so there is no shared period to measure change over.
    assert body["common_period"] is None
    assert body["markets"][0]["common_change_pct"] is None


def test_order_of_markets_is_kept(client):
    body = compare(client, "Ïsle Testa", "Testland").json()
    assert [m["market"]["label"] for m in body["markets"]] == ["Ïsle Testa", "Testland"]


def test_markets_are_named_and_internal_ids_stay_internal(client):
    response = compare(client, "Testland", "Ïsle Testa", "Testmoor")
    assert [m["market"]["label"] for m in response.json()["markets"]] == ["Testland", "Ïsle Testa", "Testmoor"]
    assert "faostat:" not in response.text


def test_rejects_duplicates_too_many_and_unknown(client):
    commodity, markets = ids(client)
    url = "/api/prices/compare"
    dup = client.get(url, params={"commodity_id": commodity, "market_id": [markets["Testland"]] * 2})
    assert dup.status_code == 422
    many = client.get(url, params={"commodity_id": commodity, "market_id": [str(uuid.uuid4()) for _ in range(6)]})
    assert many.status_code == 422
    unknown = client.get(url, params={"commodity_id": commodity, "market_id": [str(uuid.uuid4())]})
    assert unknown.status_code == 404
    assert client.get(url, params={"commodity_id": commodity}).status_code == 422
