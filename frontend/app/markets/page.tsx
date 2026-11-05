import type { Metadata } from "next";
import { Suspense } from "react";

import { MarketExplorer } from "@/components/explore/MarketExplorer";
import { Page, PageHeader } from "@/components/ui";

export const metadata: Metadata = {
  title: "Countries · MarketLens",
  description: "Which commodities a market reports prices for, and over which years.",
};

export default function MarketsPage() {
  return (
    <Page>
      <PageHeader title="Countries">
        Pick a country to see every product it reports a price for, the years covered, and the latest price in US
        dollars. Prices are national averages.
      </PageHeader>
      <Suspense fallback={<div className="h-[32rem] animate-pulse rounded-lg bg-surface-2" />}>
        <MarketExplorer />
      </Suspense>
    </Page>
  );
}
