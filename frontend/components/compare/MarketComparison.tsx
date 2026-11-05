"use client";

import Link from "next/link";

import { CompareChart, type ChartMarket } from "@/components/compare/CompareChart";
import { Message, Panel, Select, Skeleton } from "@/components/ui";
import { useApi } from "@/hooks/useApi";
import { useUrlParams } from "@/hooks/useUrlParams";
import { api, FAOSTAT_CODES, type CommodityMarkets } from "@/lib/api";
import { formatCount, formatPercent, formatPeriod, formatPeriodRange, formatPrice } from "@/lib/format";

const MAX_MARKETS = 5;
const DEFAULT_MARKETS = 3;
const DEFAULT_COMMODITY = "Tomatoes";
/** Whole percent from 10% up, one decimal below: extra digits on a long-run change are noise. */
function roundChange(value: number): string {
  return formatPercent(Math.abs(value) >= 10 ? Math.round(value) : Math.round(value * 10) / 10);
}

const SLOT_COLORS = ["var(--series-1)", "var(--series-2)", "var(--series-3)", "var(--series-4)", "var(--series-5)"];

type Pick = { id: string; slot: number };

/**
 * Picks are kept in the URL as "id:slot". The slot fixes each market's colour, so removing one market
 * never repaints the others.
 */
function parsePicks(raw: string | null): Pick[] | null {
  if (raw === null) return null;
  return raw
    .split(",")
    .map((part) => {
      const [id, slot] = part.split(":");
      return { id, slot: Number(slot) };
    })
    .filter((p) => p.id && Number.isInteger(p.slot) && p.slot >= 0 && p.slot < MAX_MARKETS);
}

function formatPicks(picks: Pick[]): string {
  return picks.map((p) => `${p.id}:${p.slot}`).join(",");
}

/** Without a choice in the URL, start with the comparable markets that have the most records. */
function defaultPicks(coverage: CommodityMarkets): Pick[] {
  return coverage.markets
    .filter((m) => m.latest_reference_price)
    .sort((a, b) => b.records - a.records)
    .slice(0, DEFAULT_MARKETS)
    .map((m, slot) => ({ id: m.market.id, slot }));
}

export function MarketComparison() {
  const [params, setParams] = useUrlParams();
  const category = params.get("category") ?? "";

  const categories = useApi(`categories:${FAOSTAT_CODES}`, (signal) =>
    api.categories({ code_system: FAOSTAT_CODES }, signal),
  );
  const commodities = useApi(`commodities:${FAOSTAT_CODES}:${category}`, (signal) =>
    api.commodities({ category: category || undefined, code_system: FAOSTAT_CODES }, signal),
  );
  const commodityList = commodities.status === "success" ? commodities.data.items : [];
  const commodityId =
    commodityList.find((c) => c.id === params.get("commodity"))?.id ??
    commodityList.find((c) => c.name === DEFAULT_COMMODITY)?.id ??
    commodityList[0]?.id ??
    null;

  const coverage = useApi(commodityId ? `commodity-markets:${commodityId}` : null, (signal) =>
    api.commodityMarkets(commodityId!, signal),
  );
  const coverageData = coverage.status === "success" ? coverage.data : null;
  const known = new Set(coverageData?.markets.map((m) => m.market.id));
  const picks = coverageData
    ? (parsePicks(params.get("markets"))?.filter((p) => known.has(p.id)) ?? defaultPicks(coverageData))
    : [];
  const ids = picks.map((p) => p.id);

  const comparison = useApi(commodityId && ids.length ? `compare:${commodityId}:${ids.join(",")}` : null, (signal) =>
    api.compare({ commodity_id: commodityId!, market_ids: ids }, signal),
  );
  const data = comparison.status === "success" ? comparison.data : null;
  const error = [categories, commodities, coverage, comparison].find((s) => s.status === "error");

  const setPicks = (next: Pick[]) => setParams({ markets: formatPicks(next) });
  const add = (id: string) => {
    const used = new Set(picks.map((p) => p.slot));
    const slot = [...Array(MAX_MARKETS).keys()].find((s) => !used.has(s));
    if (slot !== undefined) setPicks([...picks, { id, slot }]);
  };
  const remove = (id: string) => setPicks(picks.filter((p) => p.id !== id));
  const colorOf = (id: string) => SLOT_COLORS[picks.find((p) => p.id === id)?.slot ?? 0];

  const available = (coverageData?.markets ?? []).filter((m) => !ids.includes(m.market.id));
  const comparable = data?.markets.filter((m) => m.comparable && m.series) ?? [];
  const notComparable = data?.markets.filter((m) => !m.comparable) ?? [];
  const chartMarkets: ChartMarket[] = comparable.map((m) => ({
    id: m.market.id,
    label: m.market.label,
    color: colorOf(m.market.id),
    points: m.series!.points,
  }));
  const common = data?.common_period;

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row">
        <Select
          id="category"
          label="Category"
          value={category}
          onChange={(value) => setParams({ category: value || null, commodity: null, markets: null })}
        >
          <option value="">All categories</option>
          {categories.status === "success" &&
            categories.data.map((c) => (
              <option key={c.category} value={c.category}>{c.category} ({c.commodities})</option>
            ))}
        </Select>
        <Select
          id="commodity"
          label="Product"
          value={commodityId ?? ""}
          disabled={!commodityList.length}
          onChange={(value) => setParams({ commodity: value, markets: null })}
        >
          {commodityList.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
        </Select>
        <Select
          id="add-market"
          label={`Add a country (${picks.length} of ${MAX_MARKETS})`}
          value=""
          disabled={!available.length || picks.length >= MAX_MARKETS}
          onChange={(value) => value && add(value)}
        >
          <option value="">{picks.length >= MAX_MARKETS ? "Remove one to add another" : "Choose a country"}</option>
          {available.map((m) => (
            <option key={m.market.id} value={m.market.id}>
              {m.market.label}
              {m.latest_reference_price ? "" : " (no USD prices)"}
            </option>
          ))}
        </Select>
      </div>

      {error?.status === "error" ? (
        <Message title="Couldn't load the comparison">{error.message}. Check that the API is running.</Message>
      ) : coverageData && !coverageData.markets.length ? (
        <Message title="No prices recorded">This commodity has no price records in any market.</Message>
      ) : coverageData && !picks.length ? (
        <Message title="No countries chosen">Add a country to start comparing.</Message>
      ) : !data ? (
        <Skeleton className="h-[28rem]" label="Loading comparison" />
      ) : (
        <div className="space-y-4" aria-busy={comparison.status === "loading"}>
          {chartMarkets.length > 0 ? (
            <Panel>
              <div className="mb-4 flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
                <h2 className="text-lg font-semibold tracking-tight">
                  {data.commodity.name}{" "}
                  <span className="font-normal text-ink-2">in {chartMarkets.length} {chartMarkets.length === 1 ? "country" : "countries"}</span>
                </h2>
                <p className="text-sm text-ink-3">
                  {data.reference_series.currency} per {data.reference_series.unit} · annual producer price
                </p>
              </div>
              <CompareChart markets={chartMarkets} comparison={data} />
            </Panel>
          ) : (
            <Message title="Nothing to draw yet">
              None of the chosen countries reports this commodity in US dollars. Add one that does.
            </Message>
          )}

          {comparable.length > 0 && (
            <div className="overflow-x-auto rounded-lg border border-line bg-surface-1">
              <table className="w-full min-w-[36rem] text-left text-sm">
                <thead className="bg-surface-2 text-ink-2">
                  <tr>
                    <th scope="col" className="px-4 py-2.5 font-medium">Country</th>
                    <th scope="col" className="px-4 py-2.5 font-medium">Years</th>
                    <th scope="col" className="px-4 py-2.5 text-right font-medium">Latest</th>
                    <th scope="col" className="px-4 py-2.5 text-right font-medium">
                      {common ? `Change ${formatPeriodRange(common.first, common.last)}` : "Change over shared years"}
                    </th>
                    <th scope="col" className="px-4 py-2.5"><span className="sr-only">Actions</span></th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {comparable.map((m) => {
                    const points = m.series!.points;
                    const latest = points[points.length - 1];
                    return (
                      <tr key={m.market.id}>
                        <th scope="row" className="whitespace-nowrap px-4 py-2.5 font-medium">
                          <span className="flex items-center gap-2">
                            <span aria-hidden className="h-0.5 w-4 shrink-0 rounded-full" style={{ background: colorOf(m.market.id) }} />
                            {m.market.label}
                          </span>
                        </th>
                        <td className="whitespace-nowrap px-4 py-2.5 tabular-nums text-ink-2">
                          {formatPeriodRange(points[0].period, latest.period)}
                        </td>
                        <td className="whitespace-nowrap px-4 py-2.5 text-right tabular-nums">
                          {formatPrice(latest.price)} <span className="text-ink-3">({formatPeriod(latest.period, "annual")})</span>
                        </td>
                        <td className="px-4 py-2.5 text-right tabular-nums">
                          {m.common_change_pct !== null ? (
                            roundChange(m.common_change_pct)
                          ) : (
                            <span className="text-ink-3" title={common ? "No value in one of the shared years" : "Needs at least two markets with overlapping years"}>—</span>
                          )}
                        </td>
                        <td className="whitespace-nowrap px-4 py-2.5 text-right">
                          <Link
                            href={`/analysis?commodity=${data.commodity.id}&market=${m.market.id}`}
                            className="text-accent hover:underline"
                          >
                            Analyse<span className="sr-only"> {m.market.label}</span>
                          </Link>
                          <button
                            type="button"
                            onClick={() => remove(m.market.id)}
                            className="ml-4 text-ink-3 hover:text-ink"
                          >
                            Remove<span className="sr-only"> {m.market.label}</span>
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}

          {notComparable.map((m) => (
            <div key={m.market.id} className="flex items-start justify-between gap-4 rounded-md bg-warning-soft px-4 py-3 text-sm text-warning-ink">
              <p>
                <span className="font-medium">{m.market.label} isn&apos;t on the chart.</span> {m.reason}
              </p>
              <button type="button" onClick={() => remove(m.market.id)} className="shrink-0 underline">
                Remove<span className="sr-only"> {m.market.label}</span>
              </button>
            </div>
          ))}

          <footer className="space-y-2 text-xs leading-relaxed text-ink-3">
            {common && (
              <p>
                The change column compares each market&apos;s own prices in {formatPeriod(common.first, "annual")} and{" "}
                {formatPeriod(common.last, "annual")}, the first and last years every charted country reports, so all
                countries are measured over the same span.
              </p>
            )}
            {data.notes.map((note) => <p key={note}>{note}</p>)}
            {data.sources.map((source) => (
              <p key={source.dataset_name}>
                Source: {source.attribution}{" "}
                <a href={source.source_url} className="underline hover:text-ink" target="_blank" rel="noreferrer">
                  View dataset
                </a>
              </p>
            ))}
            {coverageData && (
              <p>{formatCount(coverageData.markets.filter((m) => m.latest_reference_price).length)} countries report this commodity in US dollars.</p>
            )}
          </footer>
        </div>
      )}
    </div>
  );
}
