"use client";

import Link from "next/link";

import { ImportReport } from "@/components/datasets/ImportReport";
import { ImportStatusBadge, Message, Panel, Skeleton, ValidationBadge } from "@/components/ui";
import { useApi } from "@/hooks/useApi";
import { useUrlParams } from "@/hooks/useUrlParams";
import { api, type DatasetDetail as Detail } from "@/lib/api";
import { formatCount, formatDate, formatDateTime, formatPeriodRange } from "@/lib/format";

function Provenance({ dataset }: { dataset: Detail }) {
  const rows: [string, string][] = [
    ["Source", dataset.source_name],
    ["Licence", dataset.licence],
    ["Current file", dataset.file_name ?? "—"],
    ["Source last updated", dataset.source_last_modified ? formatDate(dataset.source_last_modified) : "Not recorded"],
    ["Downloaded", dataset.downloaded_at ? formatDate(dataset.downloaded_at) : "Not recorded"],
    ["Last loaded", dataset.imported_at ? formatDateTime(dataset.imported_at) : "Never"],
    ["Price records", formatCount(dataset.records)],
    // FAOSTAT markets are countries and WFP markets are towns and cities, so the neutral word is "markets".
    ["Products · markets", `${formatCount(dataset.commodities)} · ${formatCount(dataset.markets)}`],
    ["Years", dataset.first_period && dataset.last_period ? formatPeriodRange(dataset.first_period, dataset.last_period) : "—"],
  ];
  return (
    <Panel className="space-y-4">
      <dl className="grid gap-x-6 gap-y-3 text-sm sm:grid-cols-2 lg:grid-cols-3">
        {rows.map(([label, value]) => (
          <div key={label} className="min-w-0">
            <dt className="text-ink-3">{label}</dt>
            <dd className="mt-0.5 break-words font-medium tabular-nums">{value}</dd>
          </div>
        ))}
      </dl>
      <p className="border-t border-line pt-4 text-xs leading-relaxed text-ink-3">
        {dataset.attribution}{" "}
        <a href={dataset.source_url} target="_blank" rel="noreferrer" className="underline hover:text-ink">
          View dataset
        </a>
      </p>
    </Panel>
  );
}

function ImportHistory({ dataset, selected, onSelect }: {
  dataset: Detail;
  selected: string | null;
  onSelect: (id: string) => void;
}) {
  return (
    <div className="overflow-x-auto rounded-lg border border-line bg-surface-1">
      <table className="w-full min-w-[44rem] text-left text-sm">
        <thead className="bg-surface-2 text-ink-2">
          <tr>
            <th scope="col" className="px-4 py-2.5 font-medium">Started</th>
            <th scope="col" className="px-4 py-2.5 font-medium">Status</th>
            <th scope="col" className="px-4 py-2.5 text-right font-medium">Rows read</th>
            <th scope="col" className="px-4 py-2.5 text-right font-medium">Inserted</th>
            <th scope="col" className="px-4 py-2.5 text-right font-medium">Updated</th>
            <th scope="col" className="px-4 py-2.5 text-right font-medium">Rejected</th>
            <th scope="col" className="px-4 py-2.5 font-medium">Quality</th>
            <th scope="col" className="px-4 py-2.5"><span className="sr-only">Report</span></th>
          </tr>
        </thead>
        <tbody className="divide-y divide-line">
          {dataset.imports.map((imp) => {
            const active = imp.id === selected;
            return (
              <tr key={imp.id} className={active ? "bg-accent-soft" : undefined}>
                <td className="px-4 py-2.5 tabular-nums">{formatDateTime(imp.started_at)}</td>
                <td className="px-4 py-2.5"><ImportStatusBadge status={imp.status} /></td>
                <td className="px-4 py-2.5 text-right tabular-nums">{formatCount(imp.records_processed)}</td>
                <td className="px-4 py-2.5 text-right tabular-nums">{formatCount(imp.records_inserted)}</td>
                <td className="px-4 py-2.5 text-right tabular-nums">{formatCount(imp.records_updated)}</td>
                <td className="px-4 py-2.5 text-right tabular-nums">{formatCount(imp.records_rejected)}</td>
                <td className="px-4 py-2.5">
                  {imp.quality ? <ValidationBadge status={imp.quality.validation_status} /> : <span className="text-ink-3">—</span>}
                </td>
                <td className="px-4 py-2.5 text-right">
                  <button
                    type="button"
                    onClick={() => onSelect(imp.id)}
                    aria-pressed={active}
                    className="whitespace-nowrap text-accent hover:underline"
                  >
                    {active ? "Showing" : "View"}
                    <span className="sr-only"> import from {formatDateTime(imp.started_at)}</span>
                  </button>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

export function DatasetDetail({ id }: { id: string }) {
  const [params, setParams] = useUrlParams();
  const dataset = useApi(`dataset:${id}`, (signal) => api.dataset(id, signal));

  if (dataset.status === "error") {
    return (
      <Message title="Couldn't load this dataset">
        {dataset.message}. <Link href="/datasets" className="underline">Back to data sources</Link>
      </Message>
    );
  }
  if (dataset.status !== "success") return <Skeleton className="h-96" label="Loading dataset" />;

  const d = dataset.data;
  // Default to the newest import that produced a report; skipped re-runs have none.
  const selected =
    d.imports.find((i) => i.id === params.get("import"))?.id ??
    d.imports.find((i) => i.quality)?.id ??
    d.imports[0]?.id ??
    null;

  return (
    <div className="space-y-8">
      <header className="max-w-3xl space-y-2">
        <Link href="/datasets" className="text-sm text-ink-3 hover:text-ink">← Data sources</Link>
        <h1 className="text-3xl font-semibold tracking-tight">{d.dataset_name}</h1>
        {d.description && <p className="text-ink-2">{d.description}</p>}
      </header>
      <Provenance dataset={d} />
      <section aria-labelledby="imports-heading" className="space-y-3">
        <div>
          <h2 id="imports-heading" className="text-lg font-semibold tracking-tight">Import history</h2>
          <p className="mt-1 text-sm text-ink-2">
            Every attempt to load a file, newest first
            {d.imports_total > d.imports.length && ` (latest ${d.imports.length} of ${d.imports_total})`}. Imports are
            run from the command line.
          </p>
        </div>
        {d.imports.length ? (
          <ImportHistory dataset={d} selected={selected} onSelect={(importId) => setParams({ import: importId })} />
        ) : (
          <Message title="No imports recorded" />
        )}
      </section>
      {selected && <ImportReport importId={selected} />}
    </div>
  );
}
