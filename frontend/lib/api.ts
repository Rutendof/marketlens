export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8010";

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
  }
}

type Params = Record<string, string | number | string[] | undefined>;

/**
 * Product lists differ per source: FAOSTAT uses CPC codes ("Maize (corn)"), WFP its own ("Maize (white)").
 * Pages built on the cross-country USD/tonne series (gallery, product and country explorers, comparison)
 * stay on FAOSTAT's products; price analysis covers every source.
 */
export const FAOSTAT_CODES = "CPC";

async function request<T>(path: string, params: Params = {}, signal?: AbortSignal) {
  const url = new URL(path, API_URL);
  for (const [key, value] of Object.entries(params)) {
    // Arrays become repeated keys (?market_id=a&market_id=b), which FastAPI reads as a list.
    for (const item of Array.isArray(value) ? value : [value]) {
      if (item !== undefined && item !== "") url.searchParams.append(key, String(item));
    }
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

export type QualitySummary = {
  validation_status: "passed" | "passed_with_warnings" | "failed";
  rows_read: number;
  rows_valid: number;
  rows_rejected: number;
  rows_excluded: number;
  rejected_share: number;
  max_rejected_share: number;
};
export type ImportStatus = "running" | "succeeded" | "failed" | "skipped";
export type DataImport = {
  id: string;
  file_name: string;
  file_sha256: string;
  status: ImportStatus;
  started_at: string;
  completed_at: string | null;
  records_processed: number;
  records_inserted: number;
  records_updated: number;
  records_rejected: number;
  message: string | null;
  quality: QualitySummary | null;
};
export type QualityReport = {
  rows_read: number;
  rows_valid: number;
  rows_rejected: number;
  rows_excluded: number;
  rejected_share: number;
  max_rejected_share: number;
  rejected_by_reason: Record<string, number>;
  excluded_by_reason: Record<string, number>;
  missing_values_by_column: Record<string, number>;
  valid_by_series_type: { currency: string; frequency: string; rows: number }[];
  valid_by_record_type: Record<string, number>;
  period_range: { first: string; last: string } | null;
  rejected_sample: { source_row: number; reason: string }[];
  load?: { inserted: number; updated: number; unchanged: number };
};
export type ImportDetail = DataImport & { dataset_id: string; dataset_name: string; report: QualityReport | null };
export type Dataset = {
  id: string;
  dataset_name: string;
  source_name: string;
  source_url: string;
  licence: string;
  attribution: string;
  description: string | null;
  file_name: string | null;
  source_last_modified: string | null;
  downloaded_at: string | null;
  imported_at: string | null;
  records: number;
  commodities: number;
  markets: number;
  first_period: string | null;
  last_period: string | null;
  latest_import: DataImport | null;
};
export type DatasetDetail = Dataset & { imports: DataImport[]; imports_total: number };
export type Overview = {
  datasets: number;
  commodities: number;
  markets: number;
  commodities_by_code_system: Record<string, number>;
  markets_by_type: Record<string, number>;
  records: number;
  records_by_record_type: Record<string, number>;
  series_types: {
    dataset_name: string;
    price_type: "producer" | "retail" | "wholesale";
    frequency: "annual" | "monthly";
    currency: "usd" | "local";
    comparability: "across_countries" | "converted" | "within_country" | "within_market";
    records: number;
    first_period: string;
    last_period: string;
  }[];
  records_by_year: { year: number; annual: number; monthly: number }[];
  last_successful_import: (DataImport & { dataset_id: string; dataset_name: string }) | null;
};

export type ReferenceSeries = { currency: string; unit: string; price_type: string; frequency: "annual" | "monthly" };
export type Coverage = {
  records: number;
  first_period: string;
  last_period: string;
  frequencies: ("annual" | "monthly")[];
  latest_reference_price: { period: string; price: number } | null;
};
export type CommodityMarkets = {
  commodity: Commodity;
  reference_series: ReferenceSeries;
  markets: (Coverage & { market: Market })[];
};
export type MarketCommodities = {
  market: Market;
  reference_series: ReferenceSeries;
  commodities: (Coverage & { commodity: Commodity })[];
};

export type CommoditySummary = {
  commodity: Commodity;
  markets: number;
  records: number;
  first_period: string;
  last_period: string;
  reference_price: { year: number; markets: number; median_price: number } | null;
  reference_change: { from_year: number; to_year: number; markets: number; median_change_pct: number } | null;
  trend: { year: number; median_price: number; markets: number }[];
};
export type CommoditySummaries = {
  reference_series: ReferenceSeries;
  min_markets: number;
  commodities: CommoditySummary[];
};

export type ComparedMarket = {
  market: Market;
  comparable: boolean;
  reason: string | null;
  available_series: string[];
  series: PriceSeries | null;
  common_change_pct: number | null;
};
export type Comparison = {
  commodity: Commodity;
  reference_series: ReferenceSeries;
  markets: ComparedMarket[];
  common_period: { first: string; last: string } | null;
  sources: Source[];
  notes: string[];
};

export const api = {
  compare: (params: { commodity_id: string; market_ids: string[] }, signal?: AbortSignal) =>
    request<Comparison>("/api/prices/compare", { commodity_id: params.commodity_id, market_id: params.market_ids }, signal),
  commoditySummaries: (signal?: AbortSignal) =>
    request<CommoditySummaries>("/api/commodities/summary", { code_system: FAOSTAT_CODES }, signal),
  overview: (signal?: AbortSignal) => request<Overview>("/api/overview", {}, signal),
  datasets: (signal?: AbortSignal) => request<Dataset[]>("/api/datasets", {}, signal),
  dataset: (id: string, signal?: AbortSignal) => request<DatasetDetail>(`/api/datasets/${encodeURIComponent(id)}`, {}, signal),
  importDetail: (id: string, signal?: AbortSignal) =>
    request<ImportDetail>(`/api/imports/${encodeURIComponent(id)}`, {}, signal),
  commodityMarkets: (id: string, signal?: AbortSignal) =>
    request<CommodityMarkets>(`/api/commodities/${encodeURIComponent(id)}/markets`, {}, signal),
  marketCommodities: (id: string, signal?: AbortSignal) =>
    request<MarketCommodities>(`/api/markets/${encodeURIComponent(id)}/commodities`, {}, signal),
  categories: (params: { code_system?: string } = {}, signal?: AbortSignal) =>
    request<Category[]>("/api/commodities/categories", params, signal),
  commodities: (params: { category?: string; code_system?: string; limit?: number }, signal?: AbortSignal) =>
    request<Page<Commodity>>("/api/commodities", { limit: 500, ...params }, signal),
  markets: (params: { commodity_id?: string; market_type?: string; limit?: number }, signal?: AbortSignal) =>
    request<Page<Market>>("/api/markets", { limit: 500, ...params }, signal),
  priceHistory: (params: { commodity_id: string; market_id: string }, signal?: AbortSignal) =>
    request<PriceHistory>("/api/prices/history", params, signal),
};
