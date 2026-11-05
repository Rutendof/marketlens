"use client";

import { CartesianGrid, Line, LineChart, ReferenceArea, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import type { Comparison } from "@/lib/api";
import { formatAxis, formatPrice } from "@/lib/format";

export type ChartMarket = { id: string; label: string; color: string; points: { period: string; price: number }[] };
type Row = { t: number } & Record<string, number | null>;
type TooltipArgs = { active?: boolean; payload?: ReadonlyArray<{ payload?: unknown }> };

const year = (period: string) => Date.UTC(Number(period.slice(0, 4)), 0, 1);

/** One row per year from the earliest to the latest point; a market's missing years are null so its line breaks. */
function toRows(markets: ChartMarket[]): Row[] {
  const all = markets.flatMap((m) => m.points.map((p) => year(p.period)));
  const first = new Date(Math.min(...all)).getUTCFullYear();
  const last = new Date(Math.max(...all)).getUTCFullYear();
  const lookup = markets.map((m) => new Map(m.points.map((p) => [year(p.period), p.price])));
  const rows: Row[] = [];
  for (let y = first; y <= last; y++) {
    const t = Date.UTC(y, 0, 1);
    const row: Row = { t };
    markets.forEach((m, i) => (row[m.id] = lookup[i].get(t) ?? null));
    rows.push(row);
  }
  return rows;
}

function ChartTooltip({ active, payload, markets, unit }: TooltipArgs & { markets: ChartMarket[]; unit: string }) {
  if (!active || !payload?.length) return null;
  const row = payload[0].payload as Row;
  return (
    <div className="min-w-44 rounded-md border border-line bg-surface-1 px-3 py-2 text-sm shadow-sm">
      <div className="mb-1 text-ink-3">{new Date(row.t).getUTCFullYear()} · {unit}</div>
      {markets.map((m) => (
        <div key={m.id} className="flex items-center gap-2 tabular-nums">
          <span aria-hidden className="h-0.5 w-3 rounded-full" style={{ background: m.color }} />
          <span className="text-ink-2">{m.label}</span>
          <span className="ml-auto pl-3 font-medium text-ink">
            {row[m.id] == null ? <span className="font-normal text-ink-3">not reported</span> : formatPrice(row[m.id]!)}
          </span>
        </div>
      ))}
    </div>
  );
}

export function CompareChart({ markets, comparison }: { markets: ChartMarket[]; comparison: Comparison }) {
  const rows = toRows(markets);
  const max = Math.max(...markets.flatMap((m) => m.points.map((p) => p.price)));
  const unit = `${comparison.reference_series.currency} / ${comparison.reference_series.unit}`;
  const span = new Date(rows[rows.length - 1].t).getUTCFullYear() - new Date(rows[0].t).getUTCFullYear();
  const step = span > 24 ? 5 : span > 10 ? 2 : 1;
  const ticks = rows.filter((r) => new Date(r.t).getUTCFullYear() % step === 0).map((r) => r.t);
  const common = comparison.common_period;

  return (
    <div className="space-y-3">
      <ul className="flex flex-wrap gap-x-5 gap-y-1 text-sm text-ink-2" aria-label="Legend">
        {markets.map((m) => (
          <li key={m.id} className="flex items-center gap-2">
            <span aria-hidden className="h-0.5 w-4 rounded-full" style={{ background: m.color }} />
            {m.label}
          </li>
        ))}
        {common && (
          <li className="flex items-center gap-2">
            <span aria-hidden className="h-3 w-4 rounded-sm bg-surface-2" />
            Years every country reports
          </li>
        )}
      </ul>
      <div className="h-80 w-full" role="img" aria-label={`Line chart of ${unit} by year for ${markets.map((m) => m.label).join(", ")}`}>
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={rows} margin={{ top: 8, right: 16, bottom: 0, left: 0 }}>
            <CartesianGrid vertical={false} stroke="var(--grid)" strokeWidth={1} />
            {common && (
              <ReferenceArea x1={year(common.first)} x2={year(common.last)} fill="var(--surface-2)" fillOpacity={1} ifOverflow="hidden" />
            )}
            <XAxis
              dataKey="t"
              type="number"
              scale="time"
              domain={["dataMin", "dataMax"]}
              ticks={ticks}
              tickFormatter={(t: number) => String(new Date(t).getUTCFullYear())}
              tick={{ fill: "var(--text-muted)", fontSize: 12 }}
              tickLine={false}
              axisLine={{ stroke: "var(--border)" }}
            />
            <YAxis
              width={56}
              tickFormatter={(v: number) => formatAxis(v, max)}
              tick={{ fill: "var(--text-muted)", fontSize: 12 }}
              tickLine={false}
              axisLine={false}
            />
            <Tooltip
              content={(props) => <ChartTooltip {...props} markets={markets} unit={unit} />}
              cursor={{ stroke: "var(--text-muted)", strokeWidth: 1 }}
              isAnimationActive={false}
            />
            {markets.map((m) => (
              <Line
                key={m.id}
                type="linear"
                dataKey={m.id}
                name={m.label}
                stroke={m.color}
                strokeWidth={2}
                strokeLinecap="round"
                strokeLinejoin="round"
                connectNulls={false}
                // A year with no reported neighbour can't form a segment, so it gets a dot instead.
                dot={(props: { cx?: number; cy?: number; index?: number; key?: React.Key | null }) => {
                  const { cx, cy, index = 0 } = props;
                  const key = props.key ?? `${m.id}-${index}`;
                  const isolated =
                    rows[index]?.[m.id] != null && rows[index - 1]?.[m.id] == null && rows[index + 1]?.[m.id] == null;
                  return isolated && cx !== undefined && cy !== undefined ? (
                    <circle key={key} cx={cx} cy={cy} r={4} fill={m.color} stroke="var(--surface-1)" strokeWidth={2} />
                  ) : (
                    <g key={key} />
                  );
                }}
                activeDot={{ r: 4, fill: m.color, stroke: "var(--surface-1)", strokeWidth: 2 }}
                isAnimationActive={false}
              />
            ))}
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
