"use client";

import Link from "next/link";

import { FeaturedCard, pickFeatured } from "@/components/explore/MarketBoard";
import { RecordsByYearChart } from "@/components/overview/RecordsByYearChart";
import { Message, Panel, SectionHeading, Skeleton, StatStrip, ValidationBadge } from "@/components/ui";
import { useApi } from "@/hooks/useApi";
import { api, FAOSTAT_CODES, type Overview } from "@/lib/api";
import { formatCount, formatDateTime, formatPeriodRange } from "@/lib/format";

type SeriesType = Overview["series_types"][number];

const COMPARABILITY: Record<SeriesType["comparability"], string> = {
  across_countries: "Yes",
  converted: "Yes, using WFP's conversion to US dollars",
  within_country: "Within one country only",
  within_market: "No, each country has its own currency",
};

const PRICE_TYPE: Record<SeriesType["price_type"], string> = {
  producer: "Producer",
  retail: "Retail",
  wholesale: "Wholesale",
};

/** "FAOSTAT: Producer Prices" -> "FAOSTAT", "Global - Food Prices" -> "WFP". */
function sourceLabel(datasetName: string): string {
  return datasetName.startsWith("FAOSTAT") ? "FAOSTAT" : datasetName === "Global - Food Prices" ? "WFP" : datasetName;
}

function yearSpan(overview: Overview): string {
  const years = overview.records_by_year.map((r) => r.year);
  return years.length ? formatPeriodRange(`${years[0]}-01-01`, `${years[years.length - 1]}-01-01`) : "—";
}

function SeriesTypes({ overview }: { overview: Overview }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[40rem] text-left text-sm">
        <thead className="text-ink-2">
          <tr className="border-b border-line">
            <th scope="col" className="py-2 pr-4 font-medium">Source</th>
            <th scope="col" className="py-2 pr-4 font-medium">Series type</th>
            <th scope="col" className="py-2 pr-4 text-right font-medium">Records</th>
            <th scope="col" className="py-2 pr-4 font-medium">Coverage</th>
            <th scope="col" className="py-2 font-medium">Compare across countries?</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-line">
          {overview.series_types.map((s) => (
            <tr key={`${s.dataset_name}:${s.price_type}:${s.frequency}:${s.currency}`}>
              <td className="py-2.5 pr-4 text-ink-2">{sourceLabel(s.dataset_name)}</td>
              <td className="py-2.5 pr-4">
                {PRICE_TYPE[s.price_type]}, {s.frequency}, {s.currency === "usd" ? "US dollars" : "local currency"}
              </td>
              <td className="py-2.5 pr-4 text-right tabular-nums">{formatCount(s.records)}</td>
              <td className="py-2.5 pr-4 tabular-nums text-ink-2">
                {formatPeriodRange(s.first_period, s.last_period, s.frequency)}
              </td>
              <td className="py-2.5 text-ink-2">{COMPARABILITY[s.comparability]}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function LastLoad({ overview }: { overview: Overview }) {
  const latest = overview.last_successful_import;
  if (!latest) {
    return (
      <Panel>
        <p className="text-sm text-ink-2">No imports yet. Run the import CLI to load a dataset.</p>
      </Panel>
    );
  }
  return (
    <Panel className="space-y-3 text-sm">
      <Link href={`/datasets/${latest.dataset_id}`} className="font-medium hover:underline">
        {latest.dataset_name}
      </Link>
      <p className="text-ink-3">{formatDateTime(latest.completed_at ?? latest.started_at)}</p>
      <dl className="divide-y divide-line border-y border-line tabular-nums">
        {[
          ["Rows checked", formatCount(latest.records_processed)],
          ["Rejected", formatCount(latest.records_rejected)],
          [
            "Changes",
            latest.records_inserted + latest.records_updated === 0
              ? "None, data already current"
              : `${formatCount(latest.records_inserted)} new, ${formatCount(latest.records_updated)} updated`,
          ],
        ].map(([label, value]) => (
          <div key={label} className="flex justify-between gap-3 py-1.5">
            <dt className="text-ink-3">{label}</dt>
            <dd className="text-right font-medium">{value}</dd>
          </div>
        ))}
      </dl>
      {latest.quality && (
        <div className="flex items-center justify-between border-t border-line pt-3">
          <span className="text-ink-2">Quality check</span>
          <ValidationBadge status={latest.quality.validation_status} />
        </div>
      )}
    </Panel>
  );
}

function Categories() {
  const categories = useApi(`categories:${FAOSTAT_CODES}`, (signal) =>
    api.categories({ code_system: FAOSTAT_CODES }, signal),
  );
  if (categories.status === "error") return null;
  if (categories.status !== "success") return <Skeleton className="h-40" label="Loading categories" />;
  return (
    <ul className="divide-y divide-line rounded-md border border-line bg-surface-1 text-sm">
      {categories.data.map((c) => (
        <li key={c.category}>
          <Link
            href={`/commodities?category=${encodeURIComponent(c.category)}`}
            className="flex items-center justify-between px-4 py-2.5 hover:bg-surface-2"
          >
            <span>{c.category}</span>
            <span className="tabular-nums text-ink-3">{c.commodities}</span>
          </Link>
        </li>
      ))}
    </ul>
  );
}

function MarketBoard() {
  const summaries = useApi("commodity-summaries", (signal) => api.commoditySummaries(signal));
  if (summaries.status === "error") return null;
  const featured = summaries.status === "success" ? pickFeatured(summaries.data.commodities, 8) : [];
  return (
    <section aria-labelledby="board-heading" className="space-y-4">
      <SectionHeading
        id="board-heading"
        title="Most widely reported products"
        action={
          <Link href="/commodities" className="text-sm font-medium text-accent hover:underline">
            {summaries.status === "success" ? `All ${summaries.data.commodities.length} products →` : "All products →"}
          </Link>
        }
      >
        Median US dollar price per tonne across countries, in the latest year at least three countries reported.
      </SectionHeading>
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {summaries.status === "success"
          ? featured.map((s) => <FeaturedCard key={s.commodity.id} summary={s} reference={summaries.data.reference_series} />)
          : Array.from({ length: 8 }, (_, i) => <Skeleton key={i} className="h-64" label="Loading products" />)}
      </div>
    </section>
  );
}

export function OverviewDashboard() {
  const overview = useApi("overview", (signal) => api.overview(signal));

  if (overview.status === "error") {
    return <Message title="Couldn't load the overview">{overview.message}. Check that the API is running.</Message>;
  }
  if (overview.status === "success" && overview.data.records === 0) {
    return (
      <Message title="No price data loaded yet">Import a dataset with the CLI (see the README), then refresh this page.</Message>
    );
  }
  const data = overview.status === "success" ? overview.data : null;

  return (
    <div className="space-y-10">
      {data ? (
        <StatStrip
          items={[
            { label: "Price records", value: formatCount(data.records), detail: yearSpan(data) },
            {
              label: "Products",
              value: formatCount(data.commodities),
              detail: `${formatCount(data.commodities_by_code_system.CPC ?? 0)} FAOSTAT · ${formatCount(data.commodities_by_code_system.WFP ?? 0)} WFP`,
            },
            {
              label: "Countries",
              value: formatCount(data.markets_by_type.producer ?? 0),
              detail: "National farm prices, FAOSTAT",
            },
            {
              label: "City markets",
              value: formatCount(data.markets_by_type.city ?? 0),
              detail: "Retail and wholesale, WFP",
            },
          ]}
        />
      ) : (
        <Skeleton className="h-[5.5rem]" label="Loading overview" />
      )}

      <MarketBoard />

      <div className="grid grid-cols-1 gap-8 lg:grid-cols-[minmax(0,1fr)_18rem]">
        <div className="min-w-0 space-y-8">
          <section aria-labelledby="coverage-heading" className="space-y-4">
            <SectionHeading id="coverage-heading" title="Price records per year">
              How much data the sources hold for each year, annual and monthly.
            </SectionHeading>
            <Panel>{data ? <RecordsByYearChart data={data.records_by_year} /> : <Skeleton className="h-64" label="Loading chart" />}</Panel>
          </section>
          <section aria-labelledby="compare-heading" className="space-y-4">
            <SectionHeading id="compare-heading" title="What can be compared">
              Prices are kept in separate series and never mixed. Only US dollar prices mean the same thing in every
              country; a local currency compares only within one country.
            </SectionHeading>
            <Panel>{data ? <SeriesTypes overview={data} /> : <Skeleton className="h-32" label="Loading series" />}</Panel>
          </section>
        </div>

        <aside className="space-y-8">
          <section aria-labelledby="latest-import-heading" className="space-y-4">
            <SectionHeading id="latest-import-heading" title="Data last loaded" />
            {data ? <LastLoad overview={data} /> : <Skeleton className="h-36" label="Loading latest import" />}
          </section>
          <section aria-labelledby="categories-heading" className="space-y-4">
            <SectionHeading id="categories-heading" title="Browse by category" />
            <Categories />
          </section>
        </aside>
      </div>
    </div>
  );
}
