"use client";

import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import type { Overview } from "@/lib/api";
import { formatAxis, formatCount } from "@/lib/format";

type Row = Overview["records_by_year"][number];
type TooltipArgs = { active?: boolean; payload?: ReadonlyArray<{ payload?: unknown }> };

const SERIES = [
  { key: "annual", label: "Annual values", color: "var(--series-1)" },
  { key: "monthly", label: "Monthly values", color: "var(--series-2)" },
] as const;

function ChartTooltip({ active, payload }: TooltipArgs) {
  if (!active || !payload?.length) return null;
  const row = payload[0].payload as Row;
  return (
    <div className="rounded-md border border-line bg-surface-1 px-3 py-2 text-sm shadow-sm">
      <div className="text-ink-3">{row.year}</div>
      {SERIES.map((s) => (
        <div key={s.key} className="flex items-center gap-2 tabular-nums">
          <span aria-hidden className="size-2 rounded-sm" style={{ background: s.color }} />
          <span className="text-ink-2">{s.label}</span>
          <span className="ml-auto pl-3 font-medium text-ink">{formatCount(row[s.key])}</span>
        </div>
      ))}
    </div>
  );
}

export function RecordsByYearChart({ data }: { data: Row[] }) {
  const max = Math.max(...data.map((d) => d.annual + d.monthly));
  const showMonthly = data.some((d) => d.monthly > 0);
  const series = showMonthly ? SERIES : SERIES.slice(0, 1);

  return (
    <div className="space-y-3">
      {series.length > 1 && (
        <ul className="flex flex-wrap gap-x-5 gap-y-1 text-sm text-ink-2" aria-label="Legend">
          {series.map((s) => (
            <li key={s.key} className="flex items-center gap-2">
              <span aria-hidden className="size-2.5 rounded-sm" style={{ background: s.color }} />
              {s.label}
            </li>
          ))}
        </ul>
      )}
      <div className="h-64 w-full" role="img" aria-label="Stacked bar chart of price records per year, annual and monthly">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data} margin={{ top: 4, right: 8, bottom: 0, left: 0 }} barCategoryGap={2}>
            <CartesianGrid vertical={false} stroke="var(--grid)" strokeWidth={1} />
            <XAxis
              dataKey="year"
              tick={{ fill: "var(--text-muted)", fontSize: 12 }}
              tickLine={false}
              axisLine={{ stroke: "var(--border)" }}
              minTickGap={24}
            />
            <YAxis
              width={48}
              tickFormatter={(v: number) => formatAxis(v, max)}
              tick={{ fill: "var(--text-muted)", fontSize: 12 }}
              tickLine={false}
              axisLine={false}
            />
            <Tooltip content={(props) => <ChartTooltip {...props} />} cursor={{ fill: "var(--surface-2)" }} isAnimationActive={false} />
            {series.map((s, i) => (
              <Bar
                key={s.key}
                dataKey={s.key}
                stackId="records"
                fill={s.color}
                // Surface-coloured stroke leaves a gap between stacked segments.
                stroke="var(--surface-1)"
                strokeWidth={1}
                radius={i === series.length - 1 ? [3, 3, 0, 0] : 0}
                isAnimationActive={false}
              />
            ))}
          </BarChart>
        </ResponsiveContainer>
      </div>
      <details className="text-sm">
        <summary className="cursor-pointer text-ink-2 hover:text-ink">Show as table</summary>
        <div className="mt-2 max-h-64 overflow-auto rounded-md border border-line">
          <table className="w-full text-left tabular-nums">
            <thead className="sticky top-0 bg-surface-2 text-ink-2">
              <tr>
                <th scope="col" className="px-3 py-2 font-medium">Year</th>
                <th scope="col" className="px-3 py-2 text-right font-medium">Annual</th>
                <th scope="col" className="px-3 py-2 text-right font-medium">Monthly</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {data.map((row) => (
                <tr key={row.year}>
                  <td className="px-3 py-1.5">{row.year}</td>
                  <td className="px-3 py-1.5 text-right">{formatCount(row.annual)}</td>
                  <td className="px-3 py-1.5 text-right">{formatCount(row.monthly)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </div>
  );
}
