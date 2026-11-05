import Image from "next/image";

import { CategoryIcon } from "@/components/explore/CategoryIcon";
import { commodityImage } from "@/lib/commodityImages";

/**
 * The commodity's photo, filling its (relatively positioned) parent, or the category icon when there is
 * none. Photos are already resized to 640×400 by the fetch script, so Next's optimiser is skipped.
 */
export function CommodityPicture({ name, category, sizes, iconClassName }: {
  name: string;
  category: string;
  sizes: string;
  iconClassName: string;
}) {
  const image = commodityImage(name);
  if (!image) {
    return (
      <div className="flex size-full items-center justify-center bg-surface-2 text-ink-3">
        <CategoryIcon category={category} className={iconClassName} />
      </div>
    );
  }
  return (
    <Image
      src={image.file}
      alt=""
      fill
      sizes={sizes}
      unoptimized
      className="bg-surface-2 object-cover"
      title={`Photo: ${image.author.length > 80 ? `${image.author.slice(0, 77)}…` : image.author} (${image.licence}). See Photo credits.`}
    />
  );
}
