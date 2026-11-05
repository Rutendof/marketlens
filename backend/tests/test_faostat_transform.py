from datetime import date

import pytest

from app.pipeline import faostat
from app.pipeline.base import SchemaError
from tests.factories import HEADER, row, sample_rows, write_file


@pytest.fixture
def result(tmp_path):
    raw = faostat.read_raw(write_file(tmp_path / "sample.csv", sample_rows()))
    return faostat.transform(raw)


def test_counts_add_up(result):
    assert result.rows_read == 15
    assert len(result.records) == 7
    assert len(result.excluded) == 2
    assert len(result.rejected) == 6
    assert len(result.records) + len(result.excluded) + len(result.rejected) == result.rows_read


def test_rejection_reasons(result):
    assert sorted(result.rejected["reason"]) == sorted([
        "non_positive_price", "unparseable_price", "missing_price", "invalid_period", "unknown_flag", "duplicate",
    ])


def test_excluded_index_and_aggregates(result):
    assert sorted(result.excluded["reason"]) == ["aggregate_item", "unsupported_element"]


def test_rejected_rows_keep_source_row_numbers(result):
    zero = result.rejected[result.rejected["reason"] == "non_positive_price"]
    assert zero["source_row"].tolist() == [11]  # header is line 1


def test_duplicate_keeps_first_occurrence(result):
    usd_2020 = result.records[(result.records.currency == "USD") & (result.records.period_start == date(2020, 1, 1))]
    assert usd_2020["price"].tolist() == [250.5]


def test_annual_and_monthly_periods(result):
    lcu = result.records[result.records.currency == "LCU"].set_index("period_start")
    assert lcu.loc[date(2021, 1, 1)].frequency.tolist() == ["annual", "monthly"]
    assert lcu.loc[date(2021, 12, 1)].frequency == "monthly"


def test_local_currency_is_scoped_to_market(result):
    scopes = result.records.groupby("currency").currency_scope.first().to_dict()
    assert scopes == {"LCU": "local", "SLC": "local", "USD": "iso"}


def test_flags_map_to_record_types_and_are_preserved(result):
    pairs = set(zip(result.records.source_flag, result.records.record_type))
    assert pairs == {("A", "observed"), ("X", "observed"), ("B", "observed"), ("I", "estimated")}


def test_codes_and_categories(result):
    tomato = result.records[result.records.commodity_name == "Tomatoes"].iloc[0]
    assert tomato.commodity_source_code == "01234"
    assert tomato.commodity_category == "Vegetables"
    assert tomato.market_source_id == "faostat:902"
    assert tomato.market_country_code == "902"
    assert tomato.market_source_name == "Ïsle Testa"  # latin-1 decoded correctly


def test_missing_values_counted_per_column(result):
    assert result.missing_values["Value"] == 1
    assert result.missing_values["Area"] == 0


def test_missing_column_is_a_schema_error(tmp_path):
    header = [c for c in HEADER if c != "Flag"]
    path = write_file(tmp_path / "bad.csv", [row()[:-1]], header=header)
    with pytest.raises(SchemaError, match="Flag"):
        faostat.transform(faostat.read_raw(path))


def test_empty_file_is_a_schema_error(tmp_path):
    with pytest.raises(SchemaError, match="no data"):
        faostat.transform(faostat.read_raw(write_file(tmp_path / "empty.csv", [])))


def test_utf8_file_is_decoded_as_utf8(tmp_path):
    # Current FAOSTAT bulk files are UTF-8; reading them as latin-1 turned "Maté" into "MatÃ©".
    rows = [row(item="671", element="5532", value="300"), row(area="902", element="5532", value="200")]
    result = faostat.transform(faostat.read_raw(write_file(tmp_path / "utf8.csv", rows, encoding="utf-8")))
    assert set(result.records.commodity_name) == {"Maté leaves", "Maize (corn)"}
    assert "Ïsle Testa" in set(result.records.market_source_name)


def test_latin1_file_still_decodes(tmp_path):
    rows = [row(item="671", element="5532", value="300")]
    result = faostat.transform(faostat.read_raw(write_file(tmp_path / "latin1.csv", rows, encoding="latin-1")))
    assert list(result.records.commodity_name) == ["Maté leaves"]
