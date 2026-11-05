"use client";

import Link from "next/link";

import { CommodityPicture } from "@/components/explore/CommodityPicture";
import { CoverageTable } from "@/components/explore/CoverageTable";
import { Message, Select, Skeleton } from "@/components/ui";
import { useApi } from "@/hooks/useApi";
import { useUrlParams } from "@/hooks/useUrlParams";
import { api, FAOSTAT_CODES } from "@/lib/api";
import { formatCount } from "@/lib/format";

export function CommodityExplorer() {
  const [params, setParams] = useUrlParams();
  const category = params.get("category") ?? "";

  const categories = useApi(`categories:${FAOSTAT_CODES}`, (signal) =>
    api.categories({ code_system: FAOSTAT_CODES }, signal),
  );
  const commodities = useApi(`commodities:${FAOSTAT_CODES}:${category}`, (signal) =>
    api.commodities({ category: category || undefined, code_system: FAOSTAT_CODES }, signal),
  );
  const list = commodities.status === "success" ? commodities.data.items : [];
  const commodityId = list.find((c) => c.id === params.get("commodity"))?.id ?? list[0]?.id ?? null;

  const coverage = useApi(commodityId ? `commodity-markets:${commodityId}` : null, (signal) =>
    api.commodityMarkets(commodityId!, signal),
  );
  const error = [categories, commodities, coverage].find((s) => s.status === "error");
  const data = coverage.status === "success" ? coverage.data : null;

  return (
    <div className="space-y-6">
      <button
        type="button"
        onClick={() => setParams({ commodity: null })}
        className="text-sm text-ink-3 hover:text-ink"
      >
        ← All commodities
      </button>
      <div className="flex flex-col gap-4 sm:flex-row">
        <Select
          id="category"
          label="Category"
          value={category}
          onChange={(value) => setParams({ category: value || null, commodity: null })}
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
          disabled={!list.length}
          onChange={(value) => setParams({ commodity: value })}
        >
          {list.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
        </Select>
      </div>

      {error?.status === "error" ? (
        <Message title="Couldn't load commodity data">{error.message}. Check that the API is running.</Message>
      ) : commodities.status === "success" && !list.length ? (
        <Message title="No commodities in this category" />
      ) : !data ? (
        <Skeleton className="h-96" label="Loading markets" />
      ) : data.markets.length === 0 ? (
        <Message title="No prices recorded">This commodity has no price records in any market.</Message>
      ) : (
        <section aria-labelledby="markets-heading" className="space-y-3">
          <div className="flex items-center gap-4">
            <div className="relative hidden h-20 w-32 shrink-0 overflow-hidden rounded-md sm:block">
              <CommodityPicture
                name={data.commodity.name}
                category={data.commodity.category}
                sizes="8rem"
                iconClassName="size-8"
              />
            </div>
            <div>
              <h2 id="markets-heading" className="text-lg font-semibold tracking-tight">
                {data.commodity.name}{" "}
                <span className="font-normal text-ink-2">in {formatCount(data.markets.length)} countries</span>
              </h2>
              <p className="mt-1 text-sm text-ink-2">
                {formatCount(data.markets.filter((m) => m.latest_reference_price).length)} of these countries report a
                US dollar price. That is the only kind of price that can be compared between countries.{" "}
                <Link href={`/compare?commodity=${data.commodity.id}`} className="text-accent hover:underline">
                  Compare markets →
                </Link>
              </p>
            </div>
          </div>
          <CoverageTable
            nameHeading="Country"
            reference={data.reference_series}
            rows={data.markets.map((m) => ({
              ...m,
              id: m.market.id,
              name: m.market.label,
              analysisHref: `/analysis?commodity=${data.commodity.id}&market=${m.market.id}`,
            }))}
          />
        </section>
      )}
    </div>
  );
}
