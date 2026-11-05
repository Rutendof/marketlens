"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Suspense } from "react";

const NAV = [
  { href: "/", label: "Overview" },
  { href: "/analysis", label: "Price analysis" },
  { href: "/compare", label: "Compare" },
  { href: "/commodities", label: "Commodities" },
  { href: "/markets", label: "Countries" },
  { href: "/datasets", label: "Datasets" },
];

function NavLinks({ pathname }: { pathname: string | null }) {
  return (
    <nav aria-label="Main" className="-mr-4 flex min-w-0 gap-1 overflow-x-auto pr-4 text-sm sm:mr-0 sm:pr-0">
      {NAV.map((item) => {
        const active = pathname !== null && (item.href === "/" ? pathname === "/" : pathname.startsWith(item.href));
        return (
          <Link
            key={item.href}
            href={item.href}
            aria-current={active ? "page" : undefined}
            className={`whitespace-nowrap rounded-md px-3 py-1.5 ${active ? "bg-surface-2 font-medium text-ink" : "text-ink-2 hover:text-ink"}`}
          >
            {item.label}
          </Link>
        );
      })}
    </nav>
  );
}

function ActiveNav() {
  return <NavLinks pathname={usePathname()} />;
}

export function SiteHeader() {
  return (
    <header className="border-b border-line bg-surface-1">
      <div className="mx-auto flex h-14 w-full max-w-6xl items-center gap-4 px-4 sm:gap-8 sm:px-6">
        <Link href="/" className="flex shrink-0 items-center gap-2 font-semibold tracking-tight">
          <svg width="20" height="20" viewBox="0 0 20 20" aria-hidden>
            <circle cx="8.5" cy="8.5" r="6" fill="none" stroke="var(--accent)" strokeWidth="2" />
            <path d="M5.5 10l2-2.5 2 1.5 2-3" fill="none" stroke="var(--accent)" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M13 13l4.5 4.5" stroke="var(--text-primary)" strokeWidth="2" strokeLinecap="round" />
          </svg>
          MarketLens
        </Link>
        {/* On dynamic routes the pathname is request data, so the active state streams in. */}
        <Suspense fallback={<NavLinks pathname={null} />}>
          <ActiveNav />
        </Suspense>
      </div>
    </header>
  );
}
