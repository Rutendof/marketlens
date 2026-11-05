import type { Metadata } from "next";

import { DatasetList } from "@/components/datasets/DatasetList";
import { Page, PageHeader } from "@/components/ui";

export const metadata: Metadata = {
  title: "Data sources · MarketLens",
  description: "The public datasets MarketLens imports, with their provenance and import history.",
};

export default function DatasetsPage() {
  return (
    <Page>
      <PageHeader title="Data sources">
        The public sources behind every price, where they came from, and how each import went. Imports are run from
        the command line. This page is read-only.
      </PageHeader>
      <DatasetList />
    </Page>
  );
}
