import type { PriceSeries } from "@/lib/api";
import { formatPercent, formatPeriod, formatPrice, unitLabel } from "@/lib/format";

function changeTile(series: PriceSeries, first: string, last: string) {
  const { change_basis, change_pct } = series.stats;
  if (change_basis === "insufficient_coverage") {
    return { label: "Change in 12-month average", value: "—", detail: "Too few months reported to compare" };
  }
  if (change_basis === "12_month_average") {
    return { label: "Change in 12-month average", value: formatPercent(change_pct), detail: "First vs last 12 months" };
  }
  return { label: "Change over period", value: formatPercent(change_pct), detail: `${first} to ${last}` };
}

export function StatTiles({ series }: { series: PriceSeries }) {
  const { stats, points, frequency } = series;
  const first = formatPeriod(points[0].period, frequency);
  const last = formatPeriod(points[points.length - 1].period, frequency);
  const unit = unitLabel(series);

  const tiles = [
    { label: "Latest", value: formatPrice(stats.last), detail: `${unit} · ${last}` },
    { label: "Average", value: formatPrice(stats.mean), detail: `Median ${formatPrice(stats.median)}` },
    { label: "Range", value: `${formatPrice(stats.min)} – ${formatPrice(stats.max)}`, detail: unit },
    changeTile(series, first, last),
  ];

  return (
    <dl className="grid grid-cols-2 gap-px overflow-hidden rounded-lg border border-line bg-line lg:grid-cols-4">
      {tiles.map((tile) => (
        <div key={tile.label} className="bg-surface-1 px-4 py-3">
          <dt className="text-sm text-ink-2">{tile.label}</dt>
          <dd className="mt-1 text-xl font-semibold tabular-nums tracking-tight">{tile.value}</dd>
          <dd className="mt-0.5 truncate text-xs text-ink-3">{tile.detail}</dd>
        </div>
      ))}
    </dl>
  );
}
