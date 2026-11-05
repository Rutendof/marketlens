"use client";

import Link from "next/link";
import { useState } from "react";

import { CommodityPicture } from "@/components/explore/CommodityPicture";
import { FeaturedCard, commodityHref, pickFeatured, roundPrice } from "@/components/explore/MarketBoard";
import { Message, Select, Skeleton } from "@/components/ui";
import { useApi } from "@/hooks/useApi";
import { useUrlParams } from "@/hooks/useUrlParams";
import { api, type CommoditySummaries, type CommoditySummary } from "@/lib/api";
import { formatCount, formatPeriodRange } from "@/lib/format";

const FEATURED = 8;

function CompactCard({ summary, reference }: { summary: CommoditySummary; reference: CommoditySummaries["reference_series"] }) {
  const price = summary.reference_price;
  const unit = `${reference.currency}/${reference.unit === "tonne" ? "t" : reference.unit}`;
  return (
    <Link
      href={commodityHref(summary)}
      className="group flex items-center gap-3 rounded-lg border border-line bg-surface-1 p-2 pr-4 transition-[border-color,box-shadow] hover:border-line-strong hover:shadow-[0_6px_16px_-12px_rgba(27,26,22,0.35)]"
    >
      <div className="relative size-14 shrink-0 overflow-hidden rounded-md">
        <CommodityPicture name={summary.commodity.name} category={summary.commodity.category} sizes="3.5rem" iconClassName="size-6" />
      </div>
      <div className="min-w-0 flex-1">
        <h3 className="truncate text-sm font-medium" title={summary.commodity.name}>{summary.commodity.name}</h3>
        <p className="mt-0.5 truncate text-xs tabular-nums text-ink-3">
          {formatCount(summary.markets)} {summary.markets === 1 ? "country" : "countries"} ·{" "}
          {formatPeriodRange(summary.first_period, summary.last_period)}
        </p>
      </div>
      <div className="shrink-0 text-right tabular-nums">
        {price ? (
          <>
            <p className="text-sm font-semibold">{roundPrice(price.median_price)}</p>
            <p className="text-[11px] text-ink-3">{unit} · {price.year}</p>
          </>
        ) : (
          <p className="text-[11px] text-ink-3">No USD price</p>
        )}
      </div>
    </Link>
  );
}

export function CommodityGallery() {
  const [params, setParams] = useUrlParams();
  const category = params.get("category") ?? "";
  // Typed text lives in state so the input never waits on a URL update; the URL mirrors it for sharing.
  // A search started elsewhere (the sidebar) changes the URL, so pick that up too.
  const urlQuery = params.get("q") ?? "";
  const [query, setQuery] = useState(urlQuery);
  const [seenUrlQuery, setSeenUrlQuery] = useState(urlQuery);
  if (urlQuery !== seenUrlQuery) {
    setSeenUrlQuery(urlQuery);
    setQuery(urlQuery);
  }
  const summaries = useApi("commodity-summaries", (signal) => api.commoditySummaries(signal));

  if (summaries.status === "error") {
    return <Message title="Couldn't load commodities">{summaries.message}. Check that the API is running.</Message>;
  }
  if (summaries.status !== "success") {
    return (
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {Array.from({ length: 8 }, (_, i) => <Skeleton key={i} className="h-72" label="Loading commodities" />)}
      </div>
    );
  }

  const { commodities, reference_series: reference, min_markets: minMarkets } = summaries.data;
  const categories = [...new Set(commodities.map((c) => c.commodity.category))];
  const needle = query.trim().toLowerCase();
  const filtered = commodities.filter(
    (c) => (!category || c.commodity.category === category) && (!needle || c.commodity.name.toLowerCase().includes(needle)),
  );
  const showFeatured = !category && !needle;
  const featured = showFeatured ? pickFeatured(commodities, FEATURED) : [];
  const groups = categories
    .map((name) => ({ name, items: filtered.filter((c) => c.commodity.category === name) }))
    .filter((g) => g.items.length);

  return (
    <div className="space-y-10">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end">
        <div className="flex min-w-0 flex-1 flex-col gap-1.5">
          <label htmlFor="commodity-search" className="text-xs font-medium uppercase tracking-wide text-ink-3">Search</label>
          <input
            id="commodity-search"
            type="search"
            value={query}
            placeholder="Search products"
            onChange={(event) => {
              setQuery(event.target.value);
              setParams({ q: event.target.value || null });
            }}
            className="h-10 w-full rounded-md border border-line-strong bg-surface-1 px-3 text-sm text-ink placeholder:text-ink-3 hover:border-ink-3"
          />
        </div>
        <Select id="category" label="Category" value={category} onChange={(value) => setParams({ category: value || null })}>
          <option value="">All categories ({commodities.length})</option>
          {categories.map((name) => (
            <option key={name} value={name}>
              {name} ({commodities.filter((c) => c.commodity.category === name).length})
            </option>
          ))}
        </Select>
      </div>

      {featured.length > 0 && (
        <section aria-labelledby="featured-heading" className="space-y-4">
          <div>
            <h2 id="featured-heading" className="text-lg font-semibold tracking-tight">Most widely reported</h2>
            <p className="mt-1 text-sm text-ink-2">
              The products with US dollar prices from the most countries. Prices are the median across countries in the
              latest year at least {minMarkets} countries reported. The change compares only countries that reported in
              both years.
            </p>
          </div>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {featured.map((s) => <FeaturedCard key={s.commodity.id} summary={s} reference={reference} />)}
          </div>
        </section>
      )}

      {groups.length === 0 ? (
        <Message title="No products match">Try a different search or category.</Message>
      ) : (
        <section aria-labelledby="all-heading" className="space-y-6">
          <h2 id="all-heading" className="text-lg font-semibold tracking-tight">
            {showFeatured ? "All products" : `${formatCount(filtered.length)} ${filtered.length === 1 ? "product" : "products"}`}
          </h2>
          {groups.map((group) => (
            <div key={group.name} className="space-y-3">
              <h3 className="text-xs font-medium uppercase tracking-wide text-ink-3">{group.name}</h3>
              <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 xl:grid-cols-3">
                {group.items.map((s) => <CompactCard key={s.commodity.id} summary={s} reference={reference} />)}
              </div>
            </div>
          ))}
        </section>
      )}
    </div>
  );
}
