import { HealthIndicator } from "@/components/HealthIndicator";

export default function Home() {
  return (
    <main className="mx-auto flex w-full max-w-xl flex-1 flex-col justify-center gap-8 px-4 py-16">
      <header className="space-y-2">
        <h1 className="text-3xl font-semibold tracking-tight">MarketLens</h1>
        <p className="text-zinc-600 dark:text-zinc-400">
          Exploring food prices, market trends and supply chain insights through open data and analytics.
        </p>
      </header>
      <section aria-labelledby="status-heading" className="space-y-3">
        <h2 id="status-heading" className="text-sm font-medium uppercase tracking-wide text-zinc-500">
          System status
        </h2>
        <HealthIndicator />
      </section>
    </main>
  );
}
