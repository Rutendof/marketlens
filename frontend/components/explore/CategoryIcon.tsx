/**
 * Simple line drawings, one per commodity category, used where a card would show a picture.
 * Drawn on a 24×24 grid with the current text colour, so they follow the theme.
 */
const ICONS: Record<string, React.ReactNode> = {
  Cereals: (
    <>
      <path d="M12 21V7" />
      <path d="M12 9c-2-.3-3.2-1.6-3.4-3.6 2 .2 3.2 1.4 3.4 3.6Zm0 0c2-.3 3.2-1.6 3.4-3.6-2 .2-3.2 1.4-3.4 3.6Z" />
      <path d="M12 13c-2-.3-3.2-1.6-3.4-3.6 2 .2 3.2 1.4 3.4 3.6Zm0 0c2-.3 3.2-1.6 3.4-3.6-2 .2-3.2 1.4-3.4 3.6Z" />
      <path d="M12 17c-2-.3-3.2-1.6-3.4-3.6 2 .2 3.2 1.4 3.4 3.6Zm0 0c2-.3 3.2-1.6 3.4-3.6-2 .2-3.2 1.4-3.4 3.6Z" />
      <path d="M12 7V3" />
    </>
  ),
  Eggs: <path d="M12 3c3.3 0 6 5.2 6 9.5S15.3 21 12 21s-6-4.2-6-8.5S8.7 3 12 3Z" />,
  "Fibres and other crops": (
    <>
      <circle cx="9" cy="9" r="3" />
      <circle cx="15" cy="9" r="3" />
      <circle cx="12" cy="13" r="3" />
      <path d="M12 16v5M9 19l3 2 3-2" />
    </>
  ),
  "Forest products": (
    <>
      <path d="M12 3 6 13h3l-3 5h12l-3-5h3L12 3Z" />
      <path d="M12 18v3" />
    </>
  ),
  "Fruits and nuts": (
    <>
      <path d="M12 8c-1.5-1-5-1.5-6.5 1.5S5 17 7.5 19.5c1.5 1.5 3 1 4.5.5 1.5.5 3 1 4.5-.5C19 17 20 12.5 18.5 9.5S13.5 7 12 8Z" />
      <path d="M12 8c0-2 .8-3.6 2.5-5" />
      <path d="M12.5 5.5c1.5-1.2 3.2-1.3 4.5-.7-1 1.5-2.7 2-4.5.7Z" />
    </>
  ),
  Meat: (
    <>
      <path d="M14.5 4.5c2.8 0 5 2.2 5 5 0 3.6-3.6 6.5-7 6.5L9 19.5" />
      <path d="M14.5 4.5c-3.6 0-6.5 3.6-6.5 7l-3.5 3.5" />
      <circle cx="6" cy="19.5" r="1.6" />
      <circle cx="4.5" cy="16.5" r="1.6" />
    </>
  ),
  Milk: (
    <>
      <path d="M9 3h6v3l2 3v12H7V9l2-3V3Z" />
      <path d="M7 12h10" />
    </>
  ),
  "Oilseeds and oleaginous fruits": (
    <>
      <circle cx="12" cy="12" r="3.5" />
      <path d="M12 3v3M12 18v3M3 12h3M18 12h3M5.6 5.6l2.2 2.2M16.2 16.2l2.2 2.2M5.6 18.4l2.2-2.2M16.2 7.8l2.2-2.2" />
    </>
  ),
  "Other animal products": (
    <>
      <path d="m12 4 3.5 2v4L12 12l-3.5-2V6L12 4Z" />
      <path d="m8.5 12 3.5 2v4l-3.5 2L5 18v-4l3.5-2Z" />
      <path d="m15.5 12 3.5 2v4l-3.5 2-3.5-2" />
    </>
  ),
  Pulses: (
    <>
      <path d="M4 15c3-6 10-10 16-10-1 6-7 13-13 13-1.7 0-3-1.3-3-3Z" />
      <circle cx="9" cy="14" r="1.4" />
      <circle cx="12.5" cy="11.5" r="1.4" />
      <circle cx="16" cy="8.5" r="1.4" />
    </>
  ),
  "Roots and tubers": (
    <>
      <path d="M6 9c1.5-3.5 6-5 9.5-3.5S20 11 18.5 15s-6 5.5-9.5 4S4.5 12.5 6 9Z" />
      <circle cx="10" cy="10" r=".6" />
      <circle cx="14" cy="13" r=".6" />
      <circle cx="10.5" cy="15" r=".6" />
    </>
  ),
  "Spices and stimulant crops": (
    <>
      <ellipse cx="12" cy="12" rx="5.5" ry="8" transform="rotate(30 12 12)" />
      <path d="M9 6c3 2.5 3 9.5 6 12" />
    </>
  ),
  "Sugar crops": (
    <>
      <path d="M9 3v18M15 3v18" />
      <path d="M7.5 8h3M7.5 14h3M13.5 6h3M13.5 12h3M13.5 18h3" />
    </>
  ),
  "Vegetable oils and fats": <path d="M12 3c3 4.5 6 8 6 11.5a6 6 0 0 1-12 0C6 11 9 7.5 12 3Z" />,
  Vegetables: (
    <>
      <path d="M15.5 8.5 4 20l2.5-9.5a4 4 0 0 1 9-2Z" />
      <path d="M15.5 8.5 19 5M15.5 8.5l4.5.5M15.5 8.5 15 4" />
    </>
  ),
};

const FALLBACK = (
  <>
    <path d="M5 19c0-8 5-14 14-14 0 9-6 14-14 14Z" />
    <path d="M5 19 13 11" />
  </>
);

export function CategoryIcon({ category, className = "size-10" }: { category: string; className?: string }) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.5}
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
      aria-hidden
    >
      {ICONS[category] ?? FALLBACK}
    </svg>
  );
}
