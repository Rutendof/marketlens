from datetime import date
from types import SimpleNamespace

from app.services.price_history import build_series


def rows(prices, frequency="monthly", currency="LCU", scope="local"):
    return [
        SimpleNamespace(period_start=date(2000 + i // 12, i % 12 + 1, 1), price=p, currency=currency,
                        currency_scope=scope, unit="tonne", price_type="producer", frequency=frequency,
                        record_type="observed", dataset_id=None)
        for i, p in enumerate(prices)
    ]


def test_monthly_change_compares_12_month_averages_not_single_months():
    # Two identical seasonal years: point-to-point change is large, but the level is unchanged.
    year = [100, 120, 140, 160, 180, 200, 220, 200, 180, 160, 140, 120]
    stats = build_series(rows(year + year))[0].stats
    assert stats.change_basis == "12_month_average"
    assert stats.change_pct == 0.0


def test_sparse_monthly_series_reports_no_change():
    # Only six months reported per year, so each 12-month window is mostly gaps.
    sparse = [r for r in rows([100] * 36) if r.period_start.month <= 6]
    stats = build_series(sparse)[0].stats
    assert (stats.change_basis, stats.change_pct) == ("insufficient_coverage", None)


def test_short_monthly_series_reports_no_change():
    assert build_series(rows([100, 150]))[0].stats.change_basis == "insufficient_coverage"


def test_annual_series_uses_first_and_last_values():
    annual = build_series(rows([100, 150], frequency="annual", currency="USD", scope="iso"))[0].stats
    assert (annual.change_basis, annual.change_pct) == ("first_last", 50.0)


def test_series_are_never_merged_across_currency():
    mixed = rows([100, 110], currency="USD", scope="iso") + rows([5000, 5100])
    series = build_series(mixed)
    assert [s.currency for s in series] == ["USD", "LCU"]
    assert series[1].note and "local currency" in series[1].note
