"use client";

import { useEffect, useState } from "react";

export type ApiState<T> =
  | { status: "idle" }
  | { status: "loading" }
  | { status: "success"; data: T }
  | { status: "error"; message: string };

type Settled<T> = { key: string; state: Extract<ApiState<T>, { status: "success" | "error" }> };

/**
 * Runs `load` whenever `key` changes, aborting the previous request.
 * Pass `null` as the key to skip loading (e.g. until a selection exists).
 * The state is "loading" whenever the latest settled result belongs to an older key.
 */
export function useApi<T>(key: string | null, load: (signal: AbortSignal) => Promise<T>): ApiState<T> {
  const [settled, setSettled] = useState<Settled<T> | null>(null);

  useEffect(() => {
    if (key === null) return;
    const controller = new AbortController();
    load(controller.signal)
      .then((data) => setSettled({ key, state: { status: "success", data } }))
      .catch((error: unknown) => {
        if (controller.signal.aborted) return;
        const message = error instanceof Error ? error.message : "Something went wrong";
        setSettled({ key, state: { status: "error", message } });
      });
    return () => controller.abort();
    // `load` is expected to change whenever `key` does; keying on `key` avoids refetch loops.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);

  if (key === null) return { status: "idle" };
  return settled?.key === key ? settled.state : { status: "loading" };
}
