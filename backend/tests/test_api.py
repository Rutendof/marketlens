import pytest


def ids(client):
    commodities = {c["name"]: c["id"] for c in client.get("/api/commodities").json()["items"]}
    markets = {m["label"]: m["id"] for m in client.get("/api/markets").json()["items"]}
    return commodities, markets


def test_list_and_filter_commodities(client):
    body = client.get("/api/commodities").json()
    assert body["total"] == 2
    assert [c["name"] for c in body["items"]] == ["Maize (corn)", "Tomatoes"]
    assert client.get("/api/commodities", params={"category": "Cereals"}).json()["total"] == 1


def test_search_commodities_is_case_insensitive_and_escapes_wildcards(client):
    assert [c["name"] for c in client.get("/api/commodities/search", params={"q": "toma"}).json()["items"]] == [
        "Tomatoes"]
    assert client.get("/api/commodities/search", params={"q": "%"}).json()["total"] == 0


def test_categories(client):
    assert client.get("/api/commodities/categories").json() == [
        {"category": "Cereals", "commodities": 1}, {"category": "Vegetables", "commodities": 1}]


def test_markets_filtered_by_commodity(client):
    commodities, _ = ids(client)
    body = client.get("/api/markets", params={"commodity_id": commodities["Tomatoes"]}).json()
    assert [m["label"] for m in body["items"]] == ["Ïsle Testa"]


def test_markets_are_named_by_country_and_sorted_by_name(client):
    body = client.get("/api/markets").json()
    assert [m["label"] for m in body["items"]] == ["Ïsle Testa", "Testland"]  # accents sort with their base letter
    assert client.get("/api/markets/search", params={"q": "testa"}).json()["items"][0]["label"] == "Ïsle Testa"
    # Internal provenance fields stay internal.
    assert "faostat:" not in client.get("/api/markets").text


def test_history_splits_series_by_currency_and_frequency(client):
    commodities, markets = ids(client)
    body = client.get("/api/prices/history", params={
        "commodity_id": commodities["Maize (corn)"], "market_id": markets["Testland"]}).json()

    keys = [s["key"] for s in body["series"]]
    assert keys == ["producer:USD/tonne:annual", "producer:LCU/tonne:monthly", "producer:LCU/tonne:annual"]
    usd = body["series"][0]
    assert [p["price"] for p in usd["points"]] == [250.5, 275.0]
    assert usd["stats"]["change_pct"] == pytest.approx(9.78, abs=0.01)
    assert usd["currency_scope"] == "iso"
    assert body["series"][1]["currency_scope"] == "local"
    assert "local currency" in body["series"][1]["note"]
    assert usd["note"] is None
    assert not any("local currency" in note for note in body["notes"])
    assert body["sources"][0]["licence"] == "CC-BY-4.0"
    assert "FAO." in body["sources"][0]["attribution"]


def test_history_filters(client):
    commodities, markets = ids(client)
    params = {"commodity_id": commodities["Maize (corn)"], "market_id": markets["Testland"]}
    monthly = client.get("/api/prices/history", params={**params, "frequency": "monthly"}).json()
    assert [s["key"] for s in monthly["series"]] == ["producer:LCU/tonne:monthly"]
    windowed = client.get("/api/prices/history", params={**params, "currency": "USD", "start": "2021-01-01"}).json()
    assert [p["period"] for p in windowed["series"][0]["points"]] == ["2021-01-01"]


def test_history_marks_estimated_points(client):
    commodities, markets = ids(client)
    body = client.get("/api/prices/history", params={
        "commodity_id": commodities["Tomatoes"], "market_id": markets["Ïsle Testa"], "currency": "USD"}).json()
    assert body["series"][0]["estimated_points"] == 1
    assert any("estimates" in note for note in body["notes"])


def test_history_with_no_data_returns_empty_series(client):
    commodities, markets = ids(client)
    body = client.get("/api/prices/history", params={
        "commodity_id": commodities["Tomatoes"], "market_id": markets["Testland"]}).json()
    assert body["series"] == [] and body["notes"] == []


@pytest.mark.parametrize("params, status", [
    ({"commodity_id": "not-a-uuid", "market_id": "00000000-0000-0000-0000-000000000000"}, 422),
    ({"commodity_id": "00000000-0000-0000-0000-000000000000",
      "market_id": "00000000-0000-0000-0000-000000000000"}, 404),
])
def test_history_rejects_bad_input(client, params, status):
    assert client.get("/api/prices/history", params=params).status_code == status


def test_history_rejects_inverted_date_range(client):
    commodities, markets = ids(client)
    response = client.get("/api/prices/history", params={
        "commodity_id": commodities["Tomatoes"], "market_id": markets["Ïsle Testa"],
        "start": "2022-01-01", "end": "2020-01-01"})
    assert response.status_code == 422


def test_unknown_commodity_is_404(client):
    assert client.get("/api/commodities/00000000-0000-0000-0000-000000000000").status_code == 404
