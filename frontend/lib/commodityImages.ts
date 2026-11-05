import manifest from "@/lib/commodity-images.json";

/** A Commons photo saved locally by scripts/fetch_commodity_images.py, with what its licence asks us to credit. */
export type CommodityImage = {
  file: string;
  title: string;
  author: string;
  licence: string;
  licence_url: string | null;
  source: string;
};

const IMAGES = manifest as Record<string, CommodityImage>;

/** "(biological)" variants of an item share the base item's picture. */
export function commodityImage(name: string): CommodityImage | null {
  return IMAGES[name] ?? IMAGES[name.replace(/ \(biological\)$/, "")] ?? null;
}

export function allCommodityImages(): [string, CommodityImage][] {
  return Object.entries(IMAGES);
}
