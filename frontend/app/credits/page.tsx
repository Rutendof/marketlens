import type { Metadata } from "next";
import Image from "next/image";

import { Page, PageHeader } from "@/components/ui";
import { allCommodityImages, type CommodityImage } from "@/lib/commodityImages";

export const metadata: Metadata = {
  title: "Photo credits · MarketLens",
  description: "Authors and licences of the commodity photos used in MarketLens.",
};

function photos(): { image: CommodityImage; commodities: string[] }[] {
  const byFile = new Map<string, { image: CommodityImage; commodities: string[] }>();
  for (const [name, image] of allCommodityImages()) {
    const entry = byFile.get(image.file) ?? { image, commodities: [] };
    entry.commodities.push(name);
    byFile.set(image.file, entry);
  }
  return [...byFile.values()].sort((a, b) => a.commodities[0].localeCompare(b.commodities[0]));
}

export default function CreditsPage() {
  const list = photos();
  return (
    <Page>
      <PageHeader title="Photo credits">
        The commodity photos come from Wikimedia Commons and are used under the licences below. Each has been cropped
        and resized for MarketLens. Adapted photos under a ShareAlike (SA) licence are shared under that same licence.
      </PageHeader>
      <ul className="grid grid-cols-1 gap-3 md:grid-cols-2">
        {list.map(({ image, commodities }) => (
          <li key={image.file} className="flex gap-4 rounded-lg border border-line bg-surface-1 p-3">
            <div className="relative h-16 w-24 shrink-0 overflow-hidden rounded">
              <Image src={image.file} alt="" fill sizes="6rem" unoptimized className="object-cover" />
            </div>
            <div className="min-w-0 text-sm">
              <p className="font-medium">{commodities.join(" · ")}</p>
              <p className="mt-0.5 line-clamp-2 break-words text-ink-2">
                <a href={image.source} target="_blank" rel="noreferrer" className="underline hover:text-ink">
                  {image.title.replace(/^File:/, "")}
                </a>{" "}
                by {image.author}
              </p>
              <p className="mt-0.5 text-xs text-ink-3">
                {image.licence_url ? (
                  <a href={image.licence_url} target="_blank" rel="noreferrer" className="underline hover:text-ink">
                    {image.licence}
                  </a>
                ) : (
                  image.licence
                )}
                , via Wikimedia Commons · cropped and resized
              </p>
            </div>
          </li>
        ))}
      </ul>
    </Page>
  );
}
