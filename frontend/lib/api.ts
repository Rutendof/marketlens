export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8010";

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
  }
}

async function request<T>(path: string, params: Record<string, string | number | undefined> = {}, signal?: AbortSignal) {
  const url = new URL(path, API_URL);
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== "") url.searchParams.set(key, String(value));
  }
  const response = await fetch(url, { signal, cache: "no-store" });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    const detail = typeof body?.detail === "string" ? body.detail : `Request failed (HTTP ${response.status})`;
    throw new ApiError(detail, response.status);
  }
  return (await response.json()) as T;
}

export type HealthStatus = {
  status: "ok" | "degraded";
  database: "ok" | "unavailable";
};

export async function getHealth(signal?: AbortSignal): Promise<HealthStatus> {
  const response = await fetch(`${API_URL}/api/health`, { signal, cache: "no-store" });
  // A 503 still carries a useful body describing which dependency is down.
  if (!response.ok && response.status !== 503) {
    throw new Error(`Health check failed with HTTP ${response.status}`);
  }
  return response.json();
}

export type Page<T> = { items: T[]; total: number; limit: number; offset: number };
export type Commodity = { id: string; name: string; category: string };
export type Category = { category: string; commodities: number };
export type Market = { id: string; label: string; market_type: string; region_label: string | null };

export type PricePoint = { period: string; price: number; record_type: "observed" | "estimated" | "synthetic" };
export type SeriesStats = {
  count: number;
  mean: number;
  median: number;
  min: number;
  max: number;
  first: number;
  last: number;
  change_pct: number | null;
  change_basis: "first_last" | "12_month_average" | "insufficient_coverage";
};
export type PriceSeries = {
  key: string;
  currency: string;
  currency_scope: "iso" | "local";
  unit: string;
  price_type: string;
  frequency: "annual" | "monthly";
  points: PricePoint[];
  stats: SeriesStats;
  estimated_points: number;
  note: string | null;
};
export type Source = {
  dataset_name: string;
  source_name: string;
  source_url: string;
  licence: string;
  attribution: string;
};
export type PriceHistory = {
  commodity: Commodity;
  market: Market;
  series: PriceSeries[];
  sources: Source[];
  notes: string[];
};

export const api = {
  categories: (signal?: AbortSignal) => request<Category[]>("/api/commodities/categories", {}, signal),
  commodities: (params: { category?: string; limit?: number }, signal?: AbortSignal) =>
    request<Page<Commodity>>("/api/commodities", { limit: 500, ...params }, signal),
  markets: (params: { commodity_id?: string; limit?: number }, signal?: AbortSignal) =>
    request<Page<Market>>("/api/markets", { limit: 500, ...params }, signal),
  priceHistory: (params: { commodity_id: string; market_id: string }, signal?: AbortSignal) =>
    request<PriceHistory>("/api/prices/history", params, signal),
};
