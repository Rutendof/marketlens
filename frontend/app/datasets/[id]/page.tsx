import type { Metadata } from "next";
import { Suspense } from "react";

import { DatasetDetail } from "@/components/datasets/DatasetDetail";
import { Page } from "@/components/ui";

export const metadata: Metadata = {
  title: "Dataset · MarketLens",
  description: "Provenance, import history and data quality reports for one dataset.",
};

async function Detail({ params }: { params: PageProps<"/datasets/[id]">["params"] }) {
  const { id } = await params;
  return <DatasetDetail id={id} />;
}

export default function DatasetPage({ params }: PageProps<"/datasets/[id]">) {
  return (
    <Page>
      {/* The id and search params are request data, so the detail streams in behind this fallback. */}
      <Suspense fallback={<div className="h-[36rem] animate-pulse rounded-lg bg-surface-2" />}>
        <Detail params={params} />
      </Suspense>
    </Page>
  );
}
