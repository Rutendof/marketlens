import type { Metadata } from "next";
import { Suspense } from "react";

import { CommoditiesView } from "@/components/explore/CommoditiesView";
import { Page, PageHeader } from "@/components/ui";

export const metadata: Metadata = {
  title: "Products · MarketLens",
  description: "Which markets report prices for a commodity, and over which years.",
};

export default function CommoditiesPage() {
  return (
    <Page>
      <PageHeader title="Products">
        Every crop and animal product in the data. Pick one to see each country that reports it, the years covered, and its latest
        price in US dollars.
      </PageHeader>
      <Suspense fallback={<div className="h-[32rem] animate-pulse rounded-lg bg-surface-2" />}>
        <CommoditiesView />
      </Suspense>
    </Page>
  );
}
