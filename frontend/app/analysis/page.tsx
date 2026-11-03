import type { Metadata } from "next";
import { Suspense } from "react";

import { PriceExplorer } from "@/components/analysis/PriceExplorer";

export const metadata: Metadata = {
  title: "Price analysis · MarketLens",
  description: "Historical producer prices for one commodity in one market.",
};

export default function AnalysisPage() {
  return (
    <main className="mx-auto w-full max-w-6xl flex-1 space-y-8 px-4 py-10 sm:px-6">
      <header className="max-w-2xl space-y-2">
        <h1 className="text-3xl font-semibold tracking-tight">Price analysis</h1>
        <p className="text-ink-2">
          Historical producer prices for a commodity in one market. Each currency and reporting frequency is a
          separate series and is never mixed with the others.
        </p>
      </header>
      {/* Reads search params, so it renders on the client inside a Suspense boundary. */}
      <Suspense fallback={<div className="h-[36rem] animate-pulse rounded-lg bg-surface-2" />}>
        <PriceExplorer />
      </Suspense>
    </main>
  );
}
