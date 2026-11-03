"use client";

import { useEffect, useState } from "react";

import { getHealth, type HealthStatus } from "@/lib/api";

type State =
  | { kind: "loading" }
  | { kind: "ready"; health: HealthStatus }
  | { kind: "error"; message: string };

export function HealthIndicator() {
  const [state, setState] = useState<State>({ kind: "loading" });

  useEffect(() => {
    const controller = new AbortController();
    getHealth(controller.signal)
      .then((health) => setState({ kind: "ready", health }))
      .catch((error: unknown) => {
        if (controller.signal.aborted) return;
        setState({ kind: "error", message: error instanceof Error ? error.message : "Unknown error" });
      });
    return () => controller.abort();
  }, []);

  const rows: { label: string; value: string; ok: boolean | null }[] =
    state.kind === "loading"
      ? [
          { label: "API", value: "Checking…", ok: null },
          { label: "Database", value: "Checking…", ok: null },
        ]
      : state.kind === "error"
        ? [
            { label: "API", value: "Unreachable", ok: false },
            { label: "Database", value: "Unknown", ok: null },
          ]
        : [
            { label: "API", value: "Reachable", ok: true },
            {
              label: "Database",
              value: state.health.database === "ok" ? "Connected" : "Unavailable",
              ok: state.health.database === "ok",
            },
          ];

  return (
    <dl className="divide-y divide-zinc-200 rounded-lg border border-zinc-200 dark:divide-zinc-800 dark:border-zinc-800">
      {rows.map((row) => (
        <div key={row.label} className="flex items-center justify-between px-4 py-3 text-sm">
          <dt className="text-zinc-600 dark:text-zinc-400">{row.label}</dt>
          <dd className="flex items-center gap-2 font-medium">
            <span
              aria-hidden
              className={`size-2 rounded-full ${
                row.ok === null ? "bg-zinc-400" : row.ok ? "bg-emerald-500" : "bg-red-500"
              }`}
            />
            {row.value}
          </dd>
        </div>
      ))}
    </dl>
  );
}
