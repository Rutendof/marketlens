import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.core.db import get_db
from app.main import app
from app.services.ingestion import import_faostat
from tests.factories import row, write_file

USD, LCU = "5532", "5530"


@pytest.fixture
def summary(db_engine, tmp_path):
    rows = [
        # Maize: three markets in 2020 and 2021; 2022 reported by one market only, so it isn't "well reported".
        row(area="901", element=USD, year=2020, value="100"), row(area="901", element=USD, year=2021, value="110"),
        row(area="901", element=USD, year=2022, value="120"),
        row(area="902", element=USD, year=2020, value="200"), row(area="902", element=USD, year=2021, value="180"),
        row(area="903", element=USD, year=2020, value="300"), row(area="903", element=USD, year=2021, value="330"),
        # Wheat: USD from a single market, so there is a price but no change figure.
        row(area="904", item="15", element=USD, year=2021, value="250"),
        row(area="904", item="15", element=USD, year=2020, value="240"),
        # Tomatoes: local currency only, so no comparable price at all.
        row(area="904", item="388", element=LCU, year=2021, value="500"),
    ]
    import_faostat(db_engine, write_file(tmp_path / "summary.csv", rows))
    Session = sessionmaker(bind=db_engine)

    def override():
        with Session() as session:
            yield session

    app.dependency_overrides[get_db] = override
    response = TestClient(app).get("/api/commodities/summary")
    app.dependency_overrides.clear()
    assert response.status_code == 200
    return response


def by_name(response):
    return {c["commodity"]["name"]: c for c in response.json()["commodities"]}


def test_summary_uses_latest_well_reported_year(summary):
    maize = by_name(summary)["Maize (corn)"]
    assert (maize["markets"], maize["records"]) == (3, 7)
    assert (maize["first_period"], maize["last_period"]) == ("2020-01-01", "2022-01-01")
    assert maize["reference_price"] == {"year": 2021, "markets": 3, "median_price": 180.0}


def test_summary_change_compares_the_same_markets(summary):
    # +10%, -10%, +10% -> median +10%, not the change in the median price (200 -> 180).
    assert by_name(summary)["Maize (corn)"]["reference_change"] == {
        "from_year": 2020, "to_year": 2021, "markets": 3, "median_change_pct": 10.0}


def test_summary_falls_back_and_withholds_thin_change(summary):
    wheat = by_name(summary)["Wheat"]
    assert wheat["reference_price"] == {"year": 2021, "markets": 1, "median_price": 250.0}
    assert wheat["reference_change"] is None


def test_summary_without_reference_series(summary):
    tomatoes = by_name(summary)["Tomatoes"]
    assert tomatoes["reference_price"] is None and tomatoes["reference_change"] is None
    assert tomatoes["markets"] == 1


def test_summary_metadata_and_order(summary):
    body = summary.json()
    assert body["min_markets"] == 3
    assert body["reference_series"]["currency"] == "USD"
    assert [c["commodity"]["name"] for c in body["commodities"]] == ["Maize (corn)", "Wheat", "Tomatoes"]
    assert not any(name in summary.text for name in ("Testland", "Testa", "Testmoor", "Testvale"))


def test_summary_trend_is_median_per_well_reported_year(summary):
    by = by_name(summary)
    # 2022 has a single market, so it is left out of the trend just as it is from the headline price.
    assert by["Maize (corn)"]["trend"] == [
        {"year": 2020, "median_price": 200.0, "markets": 3},
        {"year": 2021, "median_price": 180.0, "markets": 3},
    ]
    # Too few markets in every year: no trend rather than a line drawn from one country.
    assert by["Wheat"]["trend"] == []
    assert by["Tomatoes"]["trend"] == []
