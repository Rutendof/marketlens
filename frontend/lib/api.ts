export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8010";

export type HealthStatus = {
  status: "ok" | "degraded";
  database: "ok" | "unavailable";
};

export async function getHealth(signal?: AbortSignal): Promise<HealthStatus> {
  const response = await fetch(`${API_URL}/api/health`, { signal, cache: "no-store" });
  // A 503 still carries a useful body describing which dependency is down.
  if (!response.ok && response.status !== 503) {
    throw new Error(`Health check failed with HTTP ${response.status}`);
  }
  return response.json();
}
