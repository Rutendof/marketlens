import type { PriceSeries } from "@/lib/api";
import { formatPeriod, formatPrice, unitLabel } from "@/lib/format";

/** Every value in the chart, as a table: the accessible and copyable view of the same data. */
export function PriceTable({ series }: { series: PriceSeries }) {
  const rows = [...series.points].reverse();
  return (
    <details className="group rounded-lg border border-line bg-surface-1">
      <summary className="cursor-pointer select-none px-4 py-3 text-sm font-medium text-ink-2 hover:text-ink">
        Show data table <span className="text-ink-3">({series.points.length} values)</span>
      </summary>
      <div className="max-h-80 overflow-auto border-t border-line">
        <table className="w-full text-sm">
          <caption className="sr-only">Price values, newest first, in {unitLabel(series)}</caption>
          <thead className="sticky top-0 bg-surface-1 text-left text-ink-3">
            <tr>
              <th scope="col" className="px-4 py-2 font-medium">Period</th>
              <th scope="col" className="px-4 py-2 text-right font-medium">{unitLabel(series)}</th>
              <th scope="col" className="px-4 py-2 font-medium">Record</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-line">
            {rows.map((point) => (
              <tr key={point.period}>
                <td className="px-4 py-1.5 tabular-nums">{formatPeriod(point.period, series.frequency)}</td>
                <td className="px-4 py-1.5 text-right tabular-nums">{formatPrice(point.price)}</td>
                <td className="px-4 py-1.5 text-ink-2">{point.record_type === "estimated" ? "Estimated" : "Observed"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </details>
  );
}
