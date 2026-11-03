"""Groups raw price rows into comparable series. Rows are never merged across currency, unit,
price type or frequency: each combination becomes its own series."""
import statistics
from collections import defaultdict
from collections.abc import Sequence

from sqlalchemy import Row

from app.models.enums import CurrencyScope, RecordType
from app.schemas.prices import PricePoint, PriceSeries, SeriesStats

CURRENCY_NOTES = {
    "LCU": "LCU is this market's own local currency at the time. It cannot be compared with other markets, "
           "and long series may break where the currency was redenominated.",
    "SLC": "SLC is this market's standard local currency, adjusted for redenominations. It cannot be compared "
           "with other markets.",
}


def series_key(currency: str, unit: str, price_type: str, frequency: str) -> str:
    return f"{price_type}:{currency}/{unit}:{frequency}"


def _stats(prices: list[float]) -> SeriesStats:
    first, last = prices[0], prices[-1]
    return SeriesStats(
        count=len(prices),
        mean=round(statistics.fmean(prices), 4),
        median=round(statistics.median(prices), 4),
        min=min(prices),
        max=max(prices),
        first=first,
        last=last,
        change_pct=round((last - first) / first * 100, 2) if first else None,
    )


def build_series(rows: Sequence[Row]) -> list[PriceSeries]:
    groups: dict[tuple, list[Row]] = defaultdict(list)
    for row in rows:
        groups[(row.currency, row.currency_scope, row.unit, row.price_type, row.frequency)].append(row)

    series = []
    for (currency, scope, unit, price_type, frequency), items in groups.items():
        prices = [float(r.price) for r in items]
        series.append(PriceSeries(
            key=series_key(currency, unit, price_type, frequency),
            currency=currency,
            currency_scope=scope,
            unit=unit,
            price_type=price_type,
            frequency=frequency,
            points=[PricePoint(period=r.period_start, price=float(r.price), record_type=r.record_type)
                    for r in items],
            stats=_stats(prices),
            estimated_points=sum(r.record_type == RecordType.ESTIMATED for r in items),
        ))
    # ISO currencies first (comparable across markets), then monthly before annual.
    series.sort(key=lambda s: (s.currency_scope != CurrencyScope.ISO, s.frequency != "monthly", s.currency))
    return series


def notes_for(series: list[PriceSeries]) -> list[str]:
    notes = [CURRENCY_NOTES[c] for c in sorted({s.currency for s in series}) if c in CURRENCY_NOTES]
    if any(s.estimated_points for s in series):
        notes.append("Some values are estimates rather than reported observations; they are marked as such.")
    notes.append("Historical records from a public dataset. They are not current prices and may not represent "
                 "every market.")
    return notes
