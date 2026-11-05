"use client";

import { CommodityExplorer } from "@/components/explore/CommodityExplorer";
import { CommodityGallery } from "@/components/explore/CommodityGallery";
import { useUrlParams } from "@/hooks/useUrlParams";

/** The gallery of every commodity, or one commodity's markets once a card is picked. */
export function CommoditiesView() {
  const [params] = useUrlParams();
  return params.get("commodity") ? <CommodityExplorer /> : <CommodityGallery />;
}
