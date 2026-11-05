import type { Metadata } from "next";
import { Suspense } from "react";

import { PriceExplorer } from "@/components/analysis/PriceExplorer";
import { Page, PageHeader } from "@/components/ui";

export const metadata: Metadata = {
  title: "Price analysis · MarketLens",
  description: "Historical prices for one product in one market: a whole country or a town or city market.",
};

export default function AnalysisPage() {
  return (
    <Page>
      <PageHeader title="Price analysis">
        How one product&apos;s price has moved in one market: a whole country (FAOSTAT farm prices) or a town or
        city market (WFP retail and wholesale prices). Each price type, currency, unit and frequency is a separate
        series and is never mixed with the others.
      </PageHeader>
      {/* Reads search params, so it renders on the client inside a Suspense boundary. */}
      <Suspense fallback={<div className="h-[36rem] animate-pulse rounded-lg bg-surface-2" />}>
        <PriceExplorer />
      </Suspense>
    </Page>
  );
}
