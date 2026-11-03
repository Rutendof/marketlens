import type { PriceSeries } from "@/lib/api";

const CURRENCY_LABELS: Record<string, string> = {
  LCU: "Local currency",
  SLC: "Standard local currency",
};

export function currencyLabel(currency: string): string {
  return CURRENCY_LABELS[currency] ?? currency;
}

export function seriesLabel(series: Pick<PriceSeries, "currency" | "unit" | "frequency">): string {
  const frequency = series.frequency === "monthly" ? "Monthly" : "Annual";
  return `${currencyLabel(series.currency)} per ${series.unit} · ${frequency}`;
}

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
