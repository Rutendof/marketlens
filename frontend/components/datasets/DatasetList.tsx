"use client";

import Link from "next/link";

import { ImportStatusBadge, Message, Panel, Skeleton } from "@/components/ui";
import { useApi } from "@/hooks/useApi";
import { api } from "@/lib/api";
import { formatCount, formatDateTime, formatPeriodRange } from "@/lib/format";

export function DatasetList() {
  const datasets = useApi("datasets", (signal) => api.datasets(signal));

  if (datasets.status === "error") {
    return <Message title="Couldn't load datasets">{datasets.message}. Check that the API is running.</Message>;
  }
  if (datasets.status !== "success") return <Skeleton className="h-48" label="Loading datasets" />;
  if (!datasets.data.length) {
    return <Message title="No datasets yet">Import a dataset with the CLI (see the README) to see it here.</Message>;
  }

  return (
    <ul className="space-y-4">
      {datasets.data.map((d) => (
        <li key={d.id}>
          <Panel className="space-y-4">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div className="space-y-1">
                <h2 className="text-lg font-semibold tracking-tight">
                  <Link href={`/datasets/${d.id}`} className="hover:underline">{d.dataset_name}</Link>
                </h2>
                <p className="text-sm text-ink-3">{d.source_name} · {d.licence}</p>
              </div>
              {d.latest_import && (
                <div className="text-right text-sm">
                  <ImportStatusBadge status={d.latest_import.status} />
                  <p className="mt-0.5 text-xs text-ink-3">
                    Last import {formatDateTime(d.latest_import.completed_at ?? d.latest_import.started_at)}
                  </p>
                </div>
              )}
            </div>
            {d.description && <p className="max-w-3xl text-sm text-ink-2">{d.description}</p>}
            <dl className="grid grid-cols-2 gap-4 text-sm sm:grid-cols-4">
              {[
                ["Price records", formatCount(d.records)],
                ["Commodities", formatCount(d.commodities)],
                ["Markets", formatCount(d.markets)],
                ["Years", d.first_period && d.last_period ? formatPeriodRange(d.first_period, d.last_period) : "—"],
              ].map(([label, value]) => (
                <div key={label}>
                  <dt className="text-ink-3">{label}</dt>
                  <dd className="mt-0.5 font-medium tabular-nums">{value}</dd>
                </div>
              ))}
            </dl>
            <Link href={`/datasets/${d.id}`} className="inline-block text-sm text-accent hover:underline">
              Import history and quality reports →
            </Link>
          </Panel>
        </li>
      ))}
    </ul>
  );
}
