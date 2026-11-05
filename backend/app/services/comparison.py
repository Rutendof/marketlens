"""Compare one commodity across markets on the reference series only (USD per tonne, annual).

Markets without that series are still returned, with the reason they can't be drawn alongside the others,
so the interface can explain the gap instead of silently dropping them.
"""
import uuid
from datetime import date

from sqlalchemy.orm import Session

from app.models import Market
from app.repositories import prices
from app.repositories.catalog import REFERENCE_SERIES
from app.schemas.catalog import MarketOut
from app.schemas.prices import CommonPeriod, ComparedMarket, PriceSeries
from app.services.price_history import CURRENCY_NOTES, build_series, series_key

REFERENCE_KEY = series_key(**REFERENCE_SERIES)


def _describe(series: PriceSeries) -> str:
    frequency = "monthly" if series.frequency == "monthly" else "annual"
    currency = "local currency" if series.currency_scope == "local" else series.currency
    return f"{frequency} {currency} per {series.unit}"


def _reason(available: list[PriceSeries]) -> str:
    if not available:
        return "No prices are recorded for this commodity in this market."
    kinds = sorted({_describe(s) for s in available})
    local = any(s.currency in CURRENCY_NOTES for s in available)
    because = " Each market's local currency is different, so these can't be compared between markets." if local else ""
    return f"Only reported as {', '.join(kinds)}, not annual USD per tonne.{because}"


def common_period(series: list[PriceSeries]) -> CommonPeriod | None:
    """Years every compared market reported. Needs at least two markets to mean anything."""
    if len(series) < 2:
        return None
    first = max(s.points[0].period for s in series)
    last = min(s.points[-1].period for s in series)
    return CommonPeriod(first=first, last=last) if first < last else None


def _change_over(series: PriceSeries, period: CommonPeriod | None) -> float | None:
    """Change between the first and last shared years, using this market's own values in those years."""
    if period is None:
        return None
    by_period: dict[date, float] = {p.period: p.price for p in series.points}
    start, end = by_period.get(period.first), by_period.get(period.last)
    if start is None or end is None:
        return None
    return round((end - start) / start * 100, 2)


def compare(db: Session, commodity_id: uuid.UUID, markets: list[Market]) -> tuple[list[ComparedMarket], CommonPeriod | None, set]:
    found: list[tuple[Market, PriceSeries | None, list[PriceSeries]]] = []
    dataset_ids: set[uuid.UUID] = set()
    for market in markets:
        rows = prices.price_history(db, commodity_id=commodity_id, market_id=market.id)
        series = build_series(rows)
        reference = next((s for s in series if s.key == REFERENCE_KEY), None)
        if reference:
            dataset_ids |= {r.dataset_id for r in rows if r.currency == REFERENCE_SERIES["currency"]}
        found.append((market, reference, series))

    period = common_period([ref for _, ref, _ in found if ref])
    compared = [
        ComparedMarket(
            market=MarketOut.from_model(market),
            comparable=ref is not None,
            reason=None if ref else _reason(series),
            available_series=[_describe(s) for s in series],
            series=ref,
            common_change_pct=_change_over(ref, period) if ref else None,
        )
        for market, ref, series in found
    ]
    return compared, period, dataset_ids
