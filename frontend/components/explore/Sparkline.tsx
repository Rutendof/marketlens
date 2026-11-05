type Point = { year: number; value: number };

const W = 240;
const H = 52;
const PAD = 4;

/**
 * A small trend line drawn with plain SVG. Missing years break the line instead of being bridged, and the
 * latest value gets a dot. It shows direction at a glance; the exact figures are on the product's page.
 */
export function Sparkline({ points, label, className = "" }: { points: Point[]; label: string; className?: string }) {
  if (points.length < 2) return null;
  const years = points.map((p) => p.year);
  const values = points.map((p) => p.value);
  const [minYear, maxYear] = [Math.min(...years), Math.max(...years)];
  const [min, max] = [Math.min(...values), Math.max(...values)];
  const x = (year: number) => PAD + ((year - minYear) / Math.max(1, maxYear - minYear)) * (W - 2 * PAD);
  const y = (value: number) => H - PAD - ((value - min) / (max - min || 1)) * (H - 2 * PAD);

  // Split into runs of consecutive years so a gap shows as a gap.
  const runs: Point[][] = [];
  points.forEach((p, i) => {
    if (i === 0 || p.year !== points[i - 1].year + 1) runs.push([p]);
    else runs[runs.length - 1].push(p);
  });
  const last = points[points.length - 1];

  return (
    <svg viewBox={`0 0 ${W} ${H}`} className={`block h-auto w-full ${className}`} role="img" aria-label={label}>
      {runs.map((run, i) =>
        run.length > 1 ? (
          <g key={i}>
            <path
              d={`M${x(run[0].year)},${H - PAD} ${run.map((p) => `L${x(p.year)},${y(p.value)}`).join(" ")} L${x(run[run.length - 1].year)},${H - PAD}Z`}
              fill="var(--accent)"
              opacity={0.08}
            />
            <path
              d={run.map((p, j) => `${j ? "L" : "M"}${x(p.year)},${y(p.value)}`).join(" ")}
              fill="none"
              stroke="var(--accent)"
              strokeWidth={1.75}
              strokeLinejoin="round"
              strokeLinecap="round"
              vectorEffect="non-scaling-stroke"
            />
          </g>
        ) : (
          <circle key={i} cx={x(run[0].year)} cy={y(run[0].value)} r={2} fill="var(--accent)" />
        ),
      )}
      <circle cx={x(last.year)} cy={y(last.value)} r={3.5} fill="var(--accent)" stroke="var(--surface-1)" strokeWidth={2} />
    </svg>
  );
}
