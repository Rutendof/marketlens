import type { PriceSeries } from "@/lib/api";

const CURRENCY_LABELS: Record<string, string> = {
  LCU: "Local currency",
  SLC: "Standard local currency",
};

export function currencyLabel(currency: string): string {
  return CURRENCY_LABELS[currency] ?? currency;
}

export function seriesLabel(series: Pick<PriceSeries, "currency" | "unit" | "frequency" | "price_type">): string {
  const frequency = series.frequency === "monthly" ? "Monthly" : "Annual";
  // Producer is the only type FAOSTAT has; retail and wholesale (WFP) are named because one market can have both.
  const type = series.price_type === "producer" ? "" : `${PRICE_TYPE_LABELS[series.price_type] ?? series.price_type} · `;
  return `${type}${currencyLabel(series.currency)} per ${series.unit} · ${frequency}`;
}

export const PRICE_TYPE_LABELS: Record<string, string> = {
  producer: "Producer",
  retail: "Retail",
  wholesale: "Wholesale",
};

/** Unit string for values, e.g. "USD / tonne" or "LCU / tonne". */
export function unitLabel(series: Pick<PriceSeries, "currency" | "unit">): string {
  return `${series.currency} / ${series.unit}`;
}

const full = new Intl.NumberFormat("en", { maximumFractionDigits: 2 });
const compact = new Intl.NumberFormat("en", { notation: "compact", maximumFractionDigits: 1 });

const whole = new Intl.NumberFormat("en", { maximumFractionDigits: 0 });

/** Two decimals below 1,000, whole numbers up to a million, compact above. */
export function formatPrice(value: number): string {
  const magnitude = Math.abs(value);
  if (magnitude >= 1_000_000) return compact.format(value);
  if (magnitude >= 1_000) return whole.format(value);
  return full.format(value);
}

export function formatAxis(value: number, maxValue: number): string {
  return maxValue >= 10_000 ? compact.format(value) : full.format(value);
}

export function formatPercent(value: number | null): string {
  if (value === null) return "—";
  const sign = value > 0 ? "+" : value < 0 ? "−" : "";
  return `${sign}${full.format(Math.abs(value))}%`;
}

const monthYear = new Intl.DateTimeFormat("en", { month: "short", year: "numeric", timeZone: "UTC" });

export function formatPeriod(period: string | number, frequency: "annual" | "monthly"): string {
  const date = typeof period === "number" ? new Date(period) : new Date(`${period}T00:00:00Z`);
  return frequency === "annual" ? String(date.getUTCFullYear()) : monthYear.format(date);
}

const count = new Intl.NumberFormat("en");

export function formatCount(value: number): string {
  return count.format(value);
}

/** A share in 0..1 as a percentage, e.g. 0.0123 -> "1.23%". */
export function formatShare(value: number): string {
  return `${full.format(value * 100)}%`;
}

const dateTime = new Intl.DateTimeFormat("en", { dateStyle: "medium", timeStyle: "short" });
const dateOnly = new Intl.DateTimeFormat("en", { dateStyle: "medium" });

export function formatDateTime(iso: string): string {
  return dateTime.format(new Date(iso));
}

export function formatDate(iso: string): string {
  return dateOnly.format(new Date(iso));
}

/** Period coverage, e.g. "1991–2024" or "Jan 2010 – Jan 2025". A single period prints once. */
export function formatPeriodRange(first: string, last: string, frequency: "annual" | "monthly" = "annual"): string {
  const a = formatPeriod(first, frequency);
  const b = formatPeriod(last, frequency);
  if (a === b) return a;
  return frequency === "annual" ? `${a}–${b}` : `${a} – ${b}`;
}

const REASON_LABELS: Record<string, string> = {
  missing_price: "Missing price",
  unparseable_price: "Price not a number",
  non_positive_price: "Zero or negative price",
  invalid_period: "Invalid period",
  unknown_flag: "Unknown source flag",
  duplicate: "Duplicate observation",
  unsupported_element: "Price index (not a price)",
  aggregate_item: "Aggregate item (would double-count)",
};

export function reasonLabel(reason: string): string {
  return REASON_LABELS[reason] ?? reason.replaceAll("_", " ");
}
