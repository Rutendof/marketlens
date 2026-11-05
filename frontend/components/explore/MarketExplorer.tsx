"use client";

import { CoverageTable } from "@/components/explore/CoverageTable";
import { Message, Select, Skeleton } from "@/components/ui";
import { useApi } from "@/hooks/useApi";
import { useUrlParams } from "@/hooks/useUrlParams";
import { api } from "@/lib/api";
import { formatCount } from "@/lib/format";

export function MarketExplorer() {
  const [params, setParams] = useUrlParams();

  // Countries only (FAOSTAT national prices). WFP city markets get their own explorer.
  const markets = useApi("markets:producer", (signal) => api.markets({ market_type: "producer" }, signal));
  const list = markets.status === "success" ? markets.data.items : [];
  const marketId = list.find((m) => m.id === params.get("market"))?.id ?? list[0]?.id ?? null;

  const coverage = useApi(marketId ? `market-commodities:${marketId}` : null, (signal) =>
    api.marketCommodities(marketId!, signal),
  );
  const error = [markets, coverage].find((s) => s.status === "error");
  const data = coverage.status === "success" ? coverage.data : null;
  const categories = data ? new Set(data.commodities.map((c) => c.commodity.category)).size : 0;

  return (
    <div className="space-y-6">
      <div className="max-w-sm">
        <Select
          id="market"
          label={markets.status === "success" ? `Country (${markets.data.total})` : "Country"}
          value={marketId ?? ""}
          disabled={!list.length}
          onChange={(value) => setParams({ market: value })}
        >
          {list.map((m) => <option key={m.id} value={m.id}>{m.label}</option>)}
        </Select>
      </div>

      {error?.status === "error" ? (
        <Message title="Couldn't load market data">{error.message}. Check that the API is running.</Message>
      ) : markets.status === "success" && !list.length ? (
        <Message title="No markets yet">Import a dataset to see markets here.</Message>
      ) : !data ? (
        <Skeleton className="h-96" label="Loading commodities" />
      ) : data.commodities.length === 0 ? (
        <Message title="No prices recorded">This country has no price records.</Message>
      ) : (
        <section aria-labelledby="commodities-heading" className="space-y-3">
          <div>
            <h2 id="commodities-heading" className="text-lg font-semibold tracking-tight">
              {data.market.label}{" "}
              <span className="font-normal text-ink-2">
                · {formatCount(data.commodities.length)} commodities in {categories}{" "}
                {categories === 1 ? "category" : "categories"}
              </span>
            </h2>
            <p className="mt-1 text-sm text-ink-2">
              Local-currency prices can be compared within this country over time, but not with other countries.
            </p>
          </div>
          <CoverageTable
            nameHeading="Commodity"
            reference={data.reference_series}
            rows={data.commodities.map((c) => ({
              ...c,
              id: c.commodity.id,
              name: c.commodity.name,
              group: c.commodity.category,
              analysisHref: `/analysis?commodity=${c.commodity.id}&market=${data.market.id}`,
            }))}
          />
        </section>
      )}
    </div>
  );
}
