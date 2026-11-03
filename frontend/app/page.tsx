import Link from "next/link";

import { HealthIndicator } from "@/components/HealthIndicator";

export default function Home() {
  return (
    <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-12 sm:px-6">
      <div className="grid gap-10 lg:grid-cols-[1fr_20rem]">
        <section className="max-w-2xl space-y-5">
          <h1 className="text-4xl font-semibold tracking-tight">MarketLens</h1>
          <p className="text-lg text-ink-2">
            Exploring food prices, market trends and supply chain insights through open data and analytics.
          </p>
          <p className="text-ink-2">
            MarketLens brings public food price datasets into one place, checks and cleans them, and keeps
            prices in different currencies, units and reporting frequencies apart so that every comparison is a
            fair one.
          </p>
          <Link
            href="/analysis"
            className="inline-flex h-10 items-center rounded-md bg-accent px-4 text-sm font-medium text-white hover:opacity-90"
          >
            Explore price history
          </Link>
        </section>
        <aside aria-labelledby="status-heading" className="space-y-3">
          <h2 id="status-heading" className="text-sm font-medium text-ink-2">System status</h2>
          <HealthIndicator />
        </aside>
      </div>
    </main>
  );
}
