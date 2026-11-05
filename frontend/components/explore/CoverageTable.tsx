"use client";

import Link from "next/link";
import { useState } from "react";

import type { Coverage, ReferenceSeries } from "@/lib/api";
import { formatCount, formatPeriod, formatPeriodRange, formatPrice } from "@/lib/format";

export type CoverageRow = Coverage & {
  id: string;
  name: string;
  /** Rows sharing a group are listed under one heading (e.g. commodity category). */
  group?: string;
  analysisHref: string;
};

type SortKey = "name" | "price" | "records";

const SORTS: { key: SortKey; label: string }[] = [
  { key: "name", label: "Name" },
  { key: "price", label: "Latest USD price" },
  { key: "records", label: "Records" },
];

function sortRows(rows: CoverageRow[], key: SortKey): CoverageRow[] {
  if (key === "name") return rows;
  return [...rows].sort((a, b) => {
    if (key === "records") return b.records - a.records;
    // Rows without a comparable price go last, whatever the direction.
    const pa = a.latest_reference_price?.price ?? -1;
    const pb = b.latest_reference_price?.price ?? -1;
    return pb - pa;
  });
}

function frequencies(row: Coverage): string {
  return row.frequencies.map((f) => (f === "annual" ? "Annual" : "Monthly")).join(", ");
}

export function CoverageTable({ rows, reference, nameHeading }: {
  rows: CoverageRow[];
  reference: ReferenceSeries;
  nameHeading: string;
}) {
  const [sort, setSort] = useState<SortKey>("name");
  const sorted = sortRows(rows, sort);
  // Group headings only make sense in name order; other sorts are one flat ranking.
  const grouped = sort === "name" && rows.some((r) => r.group);
  const priceHeading = `Latest ${reference.currency} / ${reference.unit}`;
  const years = new Set(rows.flatMap((r) => (r.latest_reference_price ? [r.latest_reference_price.period] : [])));

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div role="group" aria-label="Sort by" className="flex flex-wrap items-center gap-1 text-sm">
          <span className="mr-1 text-ink-3">Sort by</span>
          {SORTS.map((s) => (
            <button
              key={s.key}
              type="button"
              aria-pressed={sort === s.key}
              onClick={() => setSort(s.key)}
              className={`rounded-md px-2.5 py-1 ${
                sort === s.key ? "bg-surface-2 font-medium text-ink" : "text-ink-2 hover:text-ink"
              }`}
            >
              {s.label}
            </button>
          ))}
        </div>
        {years.size > 1 && (
          <p className="text-xs text-ink-3">Latest prices come from different years. The year is shown beside each.</p>
        )}
      </div>
      <div className="overflow-x-auto rounded-lg border border-line bg-surface-1">
        <table className="w-full min-w-[40rem] text-left text-sm">
          <thead className="bg-surface-2 text-ink-2">
            <tr>
              <th scope="col" className="px-4 py-2.5 font-medium">{nameHeading}</th>
              <th scope="col" className="px-4 py-2.5 font-medium">Years</th>
              <th scope="col" className="px-4 py-2.5 text-right font-medium">Records</th>
              <th scope="col" className="px-4 py-2.5 font-medium">Reported</th>
              <th scope="col" className="whitespace-nowrap px-4 py-2.5 text-right font-medium">{priceHeading}</th>
              <th scope="col" className="px-4 py-2.5"><span className="sr-only">Analyse</span></th>
            </tr>
          </thead>
          <tbody className="divide-y divide-line">
            {sorted.flatMap((row, i) => {
              const out = [];
              if (grouped && (i === 0 || sorted[i - 1].group !== row.group)) {
                out.push(
                  <tr key={`group:${row.group}`} className="bg-surface-0">
                    <th scope="colgroup" colSpan={6} className="px-4 py-2 text-xs font-medium uppercase tracking-wide text-ink-3">
                      {row.group}
                    </th>
                  </tr>,
                );
              }
              const price = row.latest_reference_price;
              out.push(
                <tr key={row.id} className="hover:bg-surface-2/50">
                  <th scope="row" className="px-4 py-2.5 font-medium">{row.name}</th>
                  <td className="whitespace-nowrap px-4 py-2.5 tabular-nums text-ink-2">
                    {formatPeriodRange(row.first_period, row.last_period)}
                  </td>
                  <td className="px-4 py-2.5 text-right tabular-nums">{formatCount(row.records)}</td>
                  <td className="px-4 py-2.5 text-ink-2">{frequencies(row)}</td>
                  <td className="px-4 py-2.5 text-right tabular-nums">
                    {price ? (
                      <>
                        {formatPrice(price.price)}{" "}
                        <span className="text-ink-3">({formatPeriod(price.period, reference.frequency)})</span>
                      </>
                    ) : (
                      <span className="text-ink-3">No USD series</span>
                    )}
                  </td>
                  <td className="px-4 py-2.5 text-right">
                    <Link href={row.analysisHref} className="whitespace-nowrap text-accent hover:underline">
                      Analyse<span className="sr-only"> {row.name}</span> →
                    </Link>
                  </td>
                </tr>,
              );
              return out;
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
