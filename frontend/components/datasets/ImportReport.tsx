"use client";

import { ImportStatusBadge, Message, Panel, Skeleton, StatStrip, ValidationBadge } from "@/components/ui";
import { useApi } from "@/hooks/useApi";
import { api } from "@/lib/api";
import { currencyLabel, formatCount, formatDateTime, formatShare, reasonLabel } from "@/lib/format";

function Counts({ title, counts, empty }: { title: string; counts: Record<string, number>; empty: string }) {
  const entries = Object.entries(counts).sort((a, b) => b[1] - a[1]);
  return (
    <div>
      <h4 className="mb-2 text-sm font-medium">{title}</h4>
      {entries.length ? (
        <dl className="divide-y divide-line rounded-md border border-line text-sm">
          {entries.map(([key, value]) => (
            <div key={key} className="flex justify-between gap-4 px-3 py-2">
              <dt className="text-ink-2">{reasonLabel(key)}</dt>
              <dd className="tabular-nums">{formatCount(value)}</dd>
            </div>
          ))}
        </dl>
      ) : (
        <p className="text-sm text-ink-3">{empty}</p>
      )}
    </div>
  );
}

export function ImportReport({ importId }: { importId: string }) {
  const detail = useApi(`import:${importId}`, (signal) => api.importDetail(importId, signal));

  if (detail.status === "error") return <Message title="Couldn't load the import">{detail.message}</Message>;
  if (detail.status !== "success") return <Skeleton className="h-72" label="Loading import report" />;

  const imp = detail.data;
  const report = imp.report;
  return (
    <Panel className="space-y-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h3 className="text-lg font-semibold tracking-tight">Quality report</h3>
          <p className="mt-0.5 text-sm text-ink-3">
            {imp.file_name} · {formatDateTime(imp.started_at)} · sha256 {imp.file_sha256.slice(0, 12)}…
          </p>
        </div>
        <div className="flex flex-col items-end gap-1">
          <ImportStatusBadge status={imp.status} />
          {imp.quality && <ValidationBadge status={imp.quality.validation_status} />}
        </div>
      </div>

      {imp.message && <p className="rounded-md bg-surface-2 px-4 py-3 text-sm text-ink-2">{imp.message}</p>}

      {!report ? (
        <p className="text-sm text-ink-2">
          {imp.status === "skipped"
            ? "This file had already been imported, so nothing was loaded and no new report was made."
            : "No quality report was stored for this import."}
        </p>
      ) : (
        <>
          <StatStrip
            items={[
              { label: "Rows read", value: formatCount(report.rows_read) },
              { label: "Loaded", value: formatCount(report.rows_valid), detail: "Valid price records" },
              {
                label: "Rejected",
                value: formatCount(report.rows_rejected),
                detail: `${formatShare(report.rejected_share)} of in-scope rows · limit ${formatShare(report.max_rejected_share)}`,
              },
              { label: "Excluded by design", value: formatCount(report.rows_excluded), detail: "Out of scope, not errors" },
            ]}
          />
          {report.load && (
            <p className="text-sm text-ink-2">
              Of the loaded records, {formatCount(report.load.inserted)} were new, {formatCount(report.load.updated)}{" "}
              changed and {formatCount(report.load.unchanged)} were already up to date.
            </p>
          )}
          <div className="grid gap-5 md:grid-cols-2">
            <Counts title="Why rows were rejected" counts={report.rejected_by_reason} empty="No rows were rejected." />
            <Counts title="Why rows were excluded" counts={report.excluded_by_reason} empty="No rows were excluded." />
          </div>
          {report.valid_by_series_type.length > 0 && (
            <div>
              <h4 className="mb-2 text-sm font-medium">Loaded records by series</h4>
              <dl className="divide-y divide-line rounded-md border border-line text-sm">
                {report.valid_by_series_type.map((s) => (
                  <div key={`${s.currency}:${s.frequency}`} className="flex justify-between gap-4 px-3 py-2">
                    <dt className="text-ink-2">
                      {currencyLabel(s.currency)} · {s.frequency === "monthly" ? "Monthly" : "Annual"}
                    </dt>
                    <dd className="tabular-nums">{formatCount(s.rows)}</dd>
                  </div>
                ))}
              </dl>
            </div>
          )}
          {report.rejected_sample.length > 0 && (
            <details className="text-sm">
              <summary className="cursor-pointer text-ink-2 hover:text-ink">
                Sample of rejected rows ({report.rejected_sample.length} shown, by source row number)
              </summary>
              <ul className="mt-2 grid gap-1 tabular-nums text-ink-2 sm:grid-cols-2">
                {report.rejected_sample.map((r) => (
                  <li key={r.source_row}>Row {formatCount(r.source_row)}: {reasonLabel(r.reason)}</li>
                ))}
              </ul>
            </details>
          )}
        </>
      )}
    </Panel>
  );
}
