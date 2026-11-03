"use client";

import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import type { PriceSeries } from "@/lib/api";
import { formatAxis, formatPeriod, formatPrice, unitLabel } from "@/lib/format";

type Datum = { t: number; price: number | null; estimated: boolean; isolated?: boolean };
type TooltipArgs = { active?: boolean; payload?: ReadonlyArray<{ payload?: unknown }> };

/**
 * One datum per period from first to last. Periods the source didn't report get `price: null`, so the
 * line breaks there instead of drawing a straight segment across missing data.
 */
function toData(series: PriceSeries): Datum[] {
  const byPeriod = new Map(series.points.map((p) => [Date.parse(`${p.period}T00:00:00Z`), p]));
  const times = [...byPeriod.keys()];
  const start = new Date(Math.min(...times));
  const end = Math.max(...times);
  const data: Datum[] = [];
  for (let y = start.getUTCFullYear(), m = start.getUTCMonth(); ; ) {
    const t = Date.UTC(y, m, 1);
    if (t > end) break;
    const point = byPeriod.get(t);
    data.push({ t, price: point?.price ?? null, estimated: point?.record_type === "estimated" });
    if (series.frequency === "monthly") {
      m += 1;
      if (m === 12) [y, m] = [y + 1, 0];
    } else {
      y += 1;
    }
  }
  // A reported period with no reported neighbour can't form a line segment, so it gets a dot instead.
  data.forEach((d, i) => {
    d.isolated = d.price !== null && data[i - 1]?.price == null && data[i + 1]?.price == null;
  });
  return data;
}

function yearTicks(data: Datum[]): number[] {
  const first = new Date(data[0].t).getUTCFullYear();
  const last = new Date(data[data.length - 1].t).getUTCFullYear();
  const span = last - first;
  const step = span > 24 ? 5 : span > 10 ? 2 : 1;
  const ticks = [];
  for (let year = Math.ceil(first / step) * step; year <= last; year += step) ticks.push(Date.UTC(year, 0, 1));
  return ticks;
}

function ChartTooltip({ active, payload, series }: TooltipArgs & { series: PriceSeries }) {
  if (!active || !payload?.length) return null;
  const datum = payload[0].payload as Datum;
  if (datum.price === null) return null;
  return (
    <div className="rounded-md border border-line bg-surface-1 px-3 py-2 text-sm shadow-sm">
      <div className="text-ink-3">{formatPeriod(datum.t, series.frequency)}</div>
      <div className="font-medium tabular-nums text-ink">
        {formatPrice(datum.price)} <span className="font-normal text-ink-2">{unitLabel(series)}</span>
      </div>
      {datum.estimated && <div className="mt-0.5 text-xs text-ink-3">Estimated value</div>}
    </div>
  );
}

/**
 * Hollow ring for estimated values, solid dot for isolated observations. Other observed values draw no
 * dot so a long monthly line stays clean.
 */
function PointDot(props: { cx?: number; cy?: number; payload?: Datum }) {
  const { cx, cy, payload } = props;
  if (!payload || payload.price === null || cx === undefined || cy === undefined) return <g />;
  if (payload.estimated) {
    return <circle cx={cx} cy={cy} r={4} fill="var(--surface-1)" stroke="var(--series-1)" strokeWidth={2} />;
  }
  if (payload.isolated) return <circle cx={cx} cy={cy} r={4} fill="var(--series-1)" />;
  return <g />;
}

export function PriceChart({ series }: { series: PriceSeries }) {
  const data = toData(series);
  const maxPrice = Math.max(...series.points.map((p) => p.price));

  return (
    <div className="h-80 w-full" role="img" aria-label={`Line chart of ${unitLabel(series)} over time`}>
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 8, right: 16, bottom: 0, left: 0 }}>
          <CartesianGrid vertical={false} stroke="var(--grid)" strokeWidth={1} />
          <XAxis
            dataKey="t"
            type="number"
            scale="time"
            domain={["dataMin", "dataMax"]}
            ticks={yearTicks(data)}
            tickFormatter={(t: number) => String(new Date(t).getUTCFullYear())}
            tick={{ fill: "var(--text-muted)", fontSize: 12 }}
            tickLine={false}
            axisLine={{ stroke: "var(--border)" }}
            minTickGap={16}
          />
          <YAxis
            width={56}
            tickFormatter={(v: number) => formatAxis(v, maxPrice)}
            tick={{ fill: "var(--text-muted)", fontSize: 12 }}
            tickLine={false}
            axisLine={false}
            domain={["auto", "auto"]}
          />
          <Tooltip
            content={(props) => <ChartTooltip {...props} series={series} />}
            cursor={{ stroke: "var(--text-muted)", strokeWidth: 1 }}
            isAnimationActive={false}
          />
          <Line
            type="linear"
            dataKey="price"
            stroke="var(--series-1)"
            strokeWidth={2}
            strokeLinejoin="round"
            strokeLinecap="round"
            dot={<PointDot />}
            connectNulls={false}
            activeDot={{ r: 5, fill: "var(--series-1)", stroke: "var(--surface-1)", strokeWidth: 2 }}
            isAnimationActive={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
