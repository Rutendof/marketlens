"""Groups raw price rows into comparable series. Rows are never merged across currency, unit,
price type or frequency: each combination becomes its own series."""
import statistics
from collections import defaultdict
from collections.abc import Sequence
from datetime import date

from sqlalchemy import Row

from app.models.enums import CurrencyScope, RecordType
from app.schemas.prices import PricePoint, PriceSeries, SeriesStats

CURRENCY_NOTES = {
    "LCU": "LCU is this country's own local currency at the time. It cannot be compared with other countries, "
           "and long series may break where the currency was redenominated.",
    "SLC": "SLC is this country's standard local currency, adjusted for redenominations. It cannot be compared "
           "with other countries.",
}


CONVERTED_NOTE = ("These US dollar values are WFP's conversion of the local price, not prices observed in dollars. "
                  "WFP's exchange rate can differ between markets in the same month.")
NATIONAL_CURRENCY_NOTE = ("{currency} is a national currency: it compares with other markets in the same country, "
                          "not with other countries.")


def _note(currency: str, scope: str, items: Sequence[Row]) -> str | None:
    if any(r.record_type == RecordType.CONVERTED for r in items):
        return CONVERTED_NOTE
    if currency in CURRENCY_NOTES:
        return CURRENCY_NOTES[currency]
    if scope == CurrencyScope.ISO and currency != "USD":
        return NATIONAL_CURRENCY_NOTE.format(currency=currency)
    return None


def series_key(currency: str, unit: str, price_type: str, frequency: str) -> str:
    return f"{price_type}:{currency}/{unit}:{frequency}"


SEASON_WINDOW_MONTHS = 12
# A window needs most of its months reported, otherwise its average mostly reflects which season was missed.
MIN_MONTHS_IN_WINDOW = 10


def _months_since(start: date, d: date) -> int:
    return (d.year - start.year) * 12 + d.month - start.month


def _change(items: list[Row], frequency: str) -> tuple[float | None, str]:
    """Percentage change over the series.

    Annual: first vs last value. Monthly: average of the first 12 calendar months vs the last 12, because
    comparing two single months mostly measures the season. If either window is too sparse, no figure is given.
    """
    if frequency != "monthly":
        first, last = float(items[0].price), float(items[-1].price)
        return (round((last - first) / first * 100, 2) if first else None), "first_last"

    first_period, last_period = items[0].period_start, items[-1].period_start
    if _months_since(first_period, last_period) < 2 * SEASON_WINDOW_MONTHS - 1:
        return None, "insufficient_coverage"
    head = [float(r.price) for r in items if _months_since(first_period, r.period_start) < SEASON_WINDOW_MONTHS]
    tail = [float(r.price) for r in items if _months_since(r.period_start, last_period) < SEASON_WINDOW_MONTHS]
    if len(head) < MIN_MONTHS_IN_WINDOW or len(tail) < MIN_MONTHS_IN_WINDOW:
        return None, "insufficient_coverage"
    start_mean, end_mean = statistics.fmean(head), statistics.fmean(tail)
    return round((end_mean - start_mean) / start_mean * 100, 2), "12_month_average"


def _stats(items: list[Row], frequency: str) -> SeriesStats:
    prices = [float(r.price) for r in items]
    change_pct, change_basis = _change(items, frequency)
    return SeriesStats(
        count=len(prices),
        mean=round(statistics.fmean(prices), 4),
        median=round(statistics.median(prices), 4),
        min=min(prices),
        max=max(prices),
        first=prices[0],
        last=prices[-1],
        change_pct=change_pct,
        change_basis=change_basis,
    )


def build_series(rows: Sequence[Row]) -> list[PriceSeries]:
    groups: dict[tuple, list[Row]] = defaultdict(list)
    for row in rows:
        groups[(row.currency, row.currency_scope, row.unit, row.price_type, row.frequency)].append(row)

    series = []
    for (currency, scope, unit, price_type, frequency), items in groups.items():
        series.append(PriceSeries(
            key=series_key(currency, unit, price_type, frequency),
            currency=currency,
            currency_scope=scope,
            unit=unit,
            price_type=price_type,
            frequency=frequency,
            points=[PricePoint(period=r.period_start, price=float(r.price), record_type=r.record_type)
                    for r in items],
            stats=_stats(items, frequency),
            estimated_points=sum(r.record_type == RecordType.ESTIMATED for r in items),
            note=_note(currency, scope, items),
        ))
    # US dollars first (comparable across countries), then monthly before annual.
    series.sort(key=lambda s: (s.currency != "USD", s.frequency != "monthly", s.price_type, s.currency, s.unit))
    return series


def notes_for(series: list[PriceSeries]) -> list[str]:
    """Notes that apply to the whole response. Series-specific caveats are on each series."""
    notes = []
    if any(s.estimated_points for s in series):
        notes.append("Some values are estimates rather than reported observations; they are marked as such.")
    notes.append("Historical records from a public dataset. They are not current prices and may not represent "
                 "every market.")
    return notes
