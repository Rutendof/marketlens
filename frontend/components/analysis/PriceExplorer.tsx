"use client";

import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useCallback } from "react";

import { PriceChart } from "@/components/analysis/PriceChart";
import { PriceTable } from "@/components/analysis/PriceTable";
import { StatTiles } from "@/components/analysis/StatTiles";
import { useApi } from "@/hooks/useApi";
import { api, type PriceSeries } from "@/lib/api";
import { seriesLabel } from "@/lib/format";

const DEFAULT_COMMODITY = "Tomatoes";

function Select({ id, label, value, onChange, disabled, children }: {
  id: string;
  label: string;
  value: string;
  onChange: (value: string) => void;
  disabled?: boolean;
  children: React.ReactNode;
}) {
  return (
    <div className="flex min-w-0 flex-1 flex-col gap-1.5">
      <label htmlFor={id} className="text-sm font-medium text-ink-2">{label}</label>
      <select
        id={id}
        value={value}
        disabled={disabled}
        onChange={(event) => onChange(event.target.value)}
        className="h-10 w-full rounded-md border border-line bg-surface-1 px-3 text-sm text-ink disabled:opacity-60"
      >
        {children}
      </select>
    </div>
  );
}

function SeriesTabs({ series, selected, onSelect }: {
  series: PriceSeries[];
  selected: string;
  onSelect: (key: string) => void;
}) {
  return (
    <div role="tablist" aria-label="Price series" className="flex flex-wrap gap-2">
      {series.map((s) => {
        const active = s.key === selected;
        return (
          <button
            key={s.key}
            type="button"
            role="tab"
            aria-selected={active}
            onClick={() => onSelect(s.key)}
            className={`rounded-full border px-3 py-1.5 text-sm transition-colors ${
              active
                ? "border-accent bg-accent-soft font-medium text-ink"
                : "border-line bg-surface-1 text-ink-2 hover:bg-surface-2 hover:text-ink"
            }`}
          >
            {seriesLabel(s)}
            {s.currency_scope === "iso" && <span className="ml-1.5 text-xs text-ink-3">comparable</span>}
          </button>
        );
      })}
    </div>
  );
}

function Panel({ children }: { children: React.ReactNode }) {
  return <div className="rounded-lg border border-line bg-surface-1 p-4 sm:p-6">{children}</div>;
}

function Message({ title, children }: { title: string; children?: React.ReactNode }) {
  return (
    <Panel>
      <p className="font-medium">{title}</p>
      {children && <p className="mt-1 text-sm text-ink-2">{children}</p>}
    </Panel>
  );
}

export function PriceExplorer() {
  const router = useRouter();
  const pathname = usePathname();
  const params = useSearchParams();

  const setParams = useCallback(
    (updates: Record<string, string | null>) => {
      const next = new URLSearchParams(params.toString());
      for (const [key, value] of Object.entries(updates)) {
        if (value) next.set(key, value);
        else next.delete(key);
      }
      router.replace(`${pathname}?${next.toString()}`, { scroll: false });
    },
    [params, pathname, router],
  );

  const category = params.get("category") ?? "";
  const categories = useApi("categories", (signal) => api.categories(signal));
  const commodities = useApi(`commodities:${category}`, (signal) =>
    api.commodities({ category: category || undefined }, signal),
  );

  const commodityList = commodities.status === "success" ? commodities.data.items : [];
  const commodityId =
    commodityList.find((c) => c.id === params.get("commodity"))?.id ??
    commodityList.find((c) => c.name === DEFAULT_COMMODITY)?.id ??
    commodityList[0]?.id ??
    null;

  const markets = useApi(commodityId ? `markets:${commodityId}` : null, (signal) =>
    api.markets({ commodity_id: commodityId! }, signal),
  );
  const marketList = markets.status === "success" ? markets.data.items : [];
  const marketId = marketList.find((m) => m.id === params.get("market"))?.id ?? marketList[0]?.id ?? null;

  const history = useApi(commodityId && marketId ? `history:${commodityId}:${marketId}` : null, (signal) =>
    api.priceHistory({ commodity_id: commodityId!, market_id: marketId! }, signal),
  );
  const data = history.status === "success" ? history.data : null;
  const series = data?.series.find((s) => s.key === params.get("series")) ?? data?.series[0] ?? null;

  const loadError = [categories, commodities, markets, history].find((s) => s.status === "error");

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row">
        <Select
          id="category"
          label="Category"
          value={category}
          onChange={(value) => setParams({ category: value || null, commodity: null, market: null, series: null })}
        >
          <option value="">All categories</option>
          {categories.status === "success" &&
            categories.data.map((c) => (
              <option key={c.category} value={c.category}>
                {c.category} ({c.commodities})
              </option>
            ))}
        </Select>
        <Select
          id="commodity"
          label="Commodity"
          value={commodityId ?? ""}
          disabled={!commodityList.length}
          onChange={(value) => setParams({ commodity: value, series: null })}
        >
          {commodityList.map((c) => (
            <option key={c.id} value={c.id}>{c.name}</option>
          ))}
        </Select>
        <Select
          id="market"
          label={markets.status === "success" ? `Market (${markets.data.total} with data)` : "Market"}
          value={marketId ?? ""}
          disabled={!marketList.length}
          onChange={(value) => setParams({ market: value, series: null })}
        >
          {marketList.map((m) => (
            <option key={m.id} value={m.id}>{m.label}</option>
          ))}
        </Select>
      </div>

      {loadError?.status === "error" ? (
        <Message title="Couldn't load price data">{loadError.message}. Check that the API is running.</Message>
      ) : !data || !series ? (
        data && !series ? (
          <Message title="No prices recorded">This commodity has no price records for the selected market.</Message>
        ) : (
          <Panel>
            <div className="h-[30rem] animate-pulse rounded-md bg-surface-2" aria-label="Loading prices" />
          </Panel>
        )
      ) : (
        <div className="space-y-4" aria-busy={history.status === "loading"}>
          {data.series.length > 1 && (
            <SeriesTabs series={data.series} selected={series.key} onSelect={(key) => setParams({ series: key })} />
          )}
          <StatTiles series={series} />
          <Panel>
            <div className="mb-4 flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
              <h2 className="text-lg font-semibold tracking-tight">
                {data.commodity.name} <span className="font-normal text-ink-2">in {data.market.label}</span>
              </h2>
              <p className="text-sm text-ink-3">
                {seriesLabel(series)} · producer price
                {series.estimated_points > 0 && (
                  <span className="ml-2 inline-flex items-center gap-1.5">
                    <svg width="10" height="10" aria-hidden><circle cx="5" cy="5" r="3.5" fill="none" stroke="var(--series-1)" strokeWidth="2" /></svg>
                    {series.estimated_points} estimated
                  </span>
                )}
              </p>
            </div>
            <PriceChart series={series} />
          </Panel>
          {series.note && (
            <p className="rounded-md bg-warning-soft px-4 py-3 text-sm text-warning-ink">
              {series.note}
              {data.series.some((s) => s.currency_scope === "iso") && " Use the USD series to compare markets."}
            </p>
          )}
          <PriceTable series={series} />
          <footer className="space-y-2 text-xs leading-relaxed text-ink-3">
            {data.notes.map((note) => <p key={note}>{note}</p>)}
            {data.sources.map((source) => (
              <p key={source.dataset_name}>
                Source: {source.attribution}{" "}
                <a href={source.source_url} className="underline hover:text-ink" target="_blank" rel="noreferrer">
                  View dataset
                </a>
              </p>
            ))}
          </footer>
        </div>
      )}
    </div>
  );
}
