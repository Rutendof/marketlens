import Link from "next/link";

import { CommodityPicture } from "@/components/explore/CommodityPicture";
import { Sparkline } from "@/components/explore/Sparkline";
import type { CommoditySummaries, CommoditySummary } from "@/lib/api";
import { formatCount, formatPercent, formatPrice } from "@/lib/format";

/** Medians are summaries, so whole units above 100 and one decimal on changes keep the cards readable. */
export function roundPrice(value: number): string {
  return formatPrice(value >= 100 ? Math.round(value) : value);
}

function roundChange(value: number): string {
  return formatPercent(Math.round(value * 10) / 10);
}

export function commodityHref(summary: CommoditySummary) {
  return `/commodities?commodity=${summary.commodity.id}`;
}

/** The products with a USD price from the most countries in their latest well-reported year. */
export function pickFeatured(summaries: CommoditySummary[], count: number): CommoditySummary[] {
  return summaries
    .filter((c) => c.reference_price)
    .sort((a, b) => b.reference_price!.markets - a.reference_price!.markets || a.commodity.name.localeCompare(b.commodity.name))
    .slice(0, count);
}

/** Direction and size of a change. Neutral colours: a price rise isn't good or bad in itself. */
export function ChangeBadge({ value, title }: { value: number; title?: string }) {
  const flat = Math.abs(value) < 0.05;
  return (
    <span
      title={title}
      className="inline-flex items-center gap-1 rounded bg-surface-2 px-1.5 py-0.5 text-xs font-medium tabular-nums text-ink"
    >
      {!flat && (
        <svg width="8" height="8" viewBox="0 0 10 10" aria-hidden className="text-ink-3">
          <path d={value > 0 ? "M5 1 9.5 8.5H.5z" : "M5 9 .5 1.5h9z"} fill="currentColor" />
        </svg>
      )}
      {roundChange(value)}
    </span>
  );
}

export function FeaturedCard({ summary, reference }: {
  summary: CommoditySummary;
  reference: CommoditySummaries["reference_series"];
}) {
  const price = summary.reference_price;
  const change = summary.reference_change;
  const unit = `${reference.currency}/${reference.unit === "tonne" ? "t" : reference.unit}`;
  const trend = summary.trend.map((t) => ({ year: t.year, value: t.median_price }));
  return (
    <Link
      href={commodityHref(summary)}
      className="group flex flex-col overflow-hidden rounded-lg border border-line bg-surface-1 transition-[border-color,box-shadow,transform] duration-150 hover:-translate-y-px hover:border-line-strong hover:shadow-[0_8px_20px_-12px_rgba(27,26,22,0.35)] motion-reduce:hover:translate-y-0"
    >
      <div className="relative h-36 overflow-hidden">
        <div className="absolute inset-0 transition-transform duration-300 group-hover:scale-[1.03] motion-reduce:group-hover:scale-100">
          <CommodityPicture
            name={summary.commodity.name}
            category={summary.commodity.category}
            sizes="(min-width: 1280px) 16rem, (min-width: 640px) 50vw, 100vw"
            iconClassName="size-12"
          />
        </div>
        <span className="absolute bottom-2 left-2 rounded bg-black/60 px-1.5 py-0.5 text-[11px] font-medium text-white">
          {summary.commodity.category}
        </span>
      </div>
      <div className="flex flex-1 flex-col p-4">
        <h3 className="truncate text-[15px] font-semibold tracking-tight" title={summary.commodity.name}>
          {summary.commodity.name}
        </h3>
        <div className="mt-2 flex items-center justify-between gap-2">
          <p className="tabular-nums">
            <span className="text-[26px] font-semibold leading-none tracking-tight">{price ? roundPrice(price.median_price) : "—"}</span>
            {price && <span className="ml-1 text-xs text-ink-3">{unit}</span>}
          </p>
          {change && (
            <ChangeBadge
              value={change.median_change_pct}
              title={`Median change from ${change.from_year} across ${change.markets} countries that reported both years`}
            />
          )}
        </div>
        <p className="mt-1.5 truncate text-xs text-ink-3">
          {price ? `${price.year} median · ${formatCount(price.markets)} countries` : "No US dollar prices"}
          {change && ` · vs ${change.from_year}`}
        </p>
        {trend.length > 1 && (
          <div className="mt-auto pt-4">
            <Sparkline
              points={trend}
              label={`Median price by year, ${trend[0].year} to ${trend[trend.length - 1].year}: from ${roundPrice(trend[0].value)} to ${roundPrice(trend[trend.length - 1].value)} ${unit}`}
            />
            <div className="mt-1 flex justify-between text-[11px] tabular-nums text-ink-3">
              <span>{trend[0].year}</span>
              <span>{trend[trend.length - 1].year}</span>
            </div>
          </div>
        )}
      </div>
    </Link>
  );
}
