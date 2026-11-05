import type { Metadata } from "next";
import { Suspense } from "react";

import { MarketComparison } from "@/components/compare/MarketComparison";
import { Page, PageHeader } from "@/components/ui";

export const metadata: Metadata = {
  title: "Compare countries · MarketLens",
  description: "One commodity's US dollar producer prices in up to five countries.",
};

export default function ComparePage() {
  return (
    <Page>
      <PageHeader title="Compare countries">
        One product in up to five countries. Only US dollar prices mean the same thing in every country, so those are
        the prices compared. A country without them is listed with the reason.
      </PageHeader>
      {/* Reads search params, so it renders on the client inside a Suspense boundary. */}
      <Suspense fallback={<div className="h-[32rem] animate-pulse rounded-lg bg-surface-2" />}>
        <MarketComparison />
      </Suspense>
    </Page>
  );
}
