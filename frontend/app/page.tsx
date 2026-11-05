import Link from "next/link";

import { HowItWorks } from "@/components/overview/HowItWorks";
import { OverviewDashboard } from "@/components/overview/OverviewDashboard";
import { Page, PageHeader } from "@/components/ui";

export default function Home() {
  return (
    <Page>
      <PageHeader
        title="Food prices, from farm to market"
        actions={
          <>
            <Link
              href="#how-it-works"
              className="inline-flex h-9 items-center rounded-md border border-line-strong bg-surface-1 px-3.5 text-sm font-medium text-ink hover:bg-surface-2"
            >
              How it works
            </Link>
            <Link
              href="/compare"
              className="inline-flex h-9 items-center rounded-md bg-accent-fill px-3.5 text-sm font-medium text-white hover:brightness-110"
            >
              Compare countries
            </Link>
          </>
        }
      >
        What farmers are paid in 182 countries since 1991 (FAOSTAT), and what food costs in 2,700 town and city
        markets (WFP). Historical records, checked before use, not today&apos;s prices.
      </PageHeader>
      <OverviewDashboard />
      <HowItWorks />
    </Page>
  );
}
