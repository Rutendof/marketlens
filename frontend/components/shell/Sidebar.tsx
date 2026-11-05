"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { Suspense, useEffect, useState } from "react";

import { getHealth } from "@/lib/api";

type IconName = "overview" | "analysis" | "compare" | "products" | "countries" | "datasets";

/** Simple 20px line icons, drawn for this navigation. */
function NavIcon({ name }: { name: IconName }) {
  const paths: Record<IconName, React.ReactNode> = {
    overview: <path d="M3 10.5 10 4l7 6.5M5 9v7h4v-4h2v4h4V9" />,
    analysis: <path d="M3 16h14M4 13l3.5-4 3 2.5L16 5" />,
    compare: <path d="M3 16h14M5 13V9M9 13V5M13 13V8M17 13v-3" />,
    products: <path d="M4 4h5v5H4zM11 4h5v5h-5zM4 11h5v5H4zM11 11h5v5h-5z" />,
    countries: (
      <>
        <circle cx="10" cy="10" r="7" />
        <path d="M3 10h14M10 3c2 2 2.8 4.5 2.8 7S12 15 10 17c-2-2-2.8-4.5-2.8-7S8 5 10 3Z" />
      </>
    ),
    datasets: (
      <>
        <ellipse cx="10" cy="5" rx="6" ry="2" />
        <path d="M4 5v10c0 1.1 2.7 2 6 2s6-.9 6-2V5M4 10c0 1.1 2.7 2 6 2s6-.9 6-2" />
      </>
    ),
  };
  return (
    <svg width="18" height="18" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth={1.5} strokeLinecap="round" strokeLinejoin="round" aria-hidden>
      {paths[name]}
    </svg>
  );
}

const NAV: { href: string; label: string; icon: IconName }[] = [
  { href: "/", label: "Overview", icon: "overview" },
  { href: "/analysis", label: "Price analysis", icon: "analysis" },
  { href: "/compare", label: "Compare countries", icon: "compare" },
  { href: "/commodities", label: "Products", icon: "products" },
  { href: "/markets", label: "Countries", icon: "countries" },
  { href: "/datasets", label: "Data sources", icon: "datasets" },
];

export function Logo({ compact = false }: { compact?: boolean }) {
  return (
    <Link href="/" className="flex items-center gap-2.5 text-sidebar-text">
      {/* A grain head inside a lens: the product in one mark. */}
      <svg width="28" height="28" viewBox="0 0 28 28" aria-hidden>
        <circle cx="12" cy="12" r="9" fill="none" stroke="var(--ochre)" strokeWidth="2.2" />
        <path d="M18.5 18.5 25 25" stroke="var(--ochre)" strokeWidth="2.6" strokeLinecap="round" />
        <path d="M12 17V8" stroke="var(--sidebar-text)" strokeWidth="1.5" strokeLinecap="round" />
        <path d="M12 10.5c-1.6-.2-2.6-1.2-2.8-2.8 1.6.2 2.6 1.2 2.8 2.8Zm0 0c1.6-.2 2.6-1.2 2.8-2.8-1.6.2-2.6 1.2-2.8 2.8ZM12 14c-1.6-.2-2.6-1.2-2.8-2.8 1.6.2 2.6 1.2 2.8 2.8Zm0 0c1.6-.2 2.6-1.2 2.8-2.8-1.6.2-2.6 1.2-2.8 2.8Z" fill="var(--sidebar-text)" />
      </svg>
      <span className="leading-tight">
        <span className="block text-[15px] font-semibold tracking-tight">MarketLens</span>
        {!compact && <span className="block text-[11px] text-sidebar-muted">Farm price desk</span>}
      </span>
    </Link>
  );
}

function ProductSearch({ onDone }: { onDone?: () => void }) {
  const router = useRouter();
  const [q, setQ] = useState("");
  return (
    <form
      role="search"
      onSubmit={(event) => {
        event.preventDefault();
        router.push(q.trim() ? `/commodities?q=${encodeURIComponent(q.trim())}` : "/commodities");
        setQ("");
        onDone?.();
      }}
    >
      <label htmlFor="sidebar-search" className="sr-only">Find a product</label>
      <div className="relative">
        <svg width="16" height="16" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth={1.6} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-sidebar-muted" aria-hidden>
          <circle cx="9" cy="9" r="5.5" />
          <path d="m13 13 4 4" strokeLinecap="round" />
        </svg>
        <input
          id="sidebar-search"
          type="search"
          value={q}
          onChange={(event) => setQ(event.target.value)}
          placeholder="Find a product"
          className="h-9 w-full rounded-md border border-white/10 bg-white/5 pl-9 pr-3 text-sm text-sidebar-text placeholder:text-sidebar-muted focus:border-white/25 focus:outline-none"
        />
      </div>
    </form>
  );
}

function NavLinks({ pathname, onNavigate }: { pathname: string | null; onNavigate?: () => void }) {
  return (
    <nav aria-label="Main" className="space-y-0.5">
      {NAV.map((item) => {
        const active = pathname !== null && (item.href === "/" ? pathname === "/" : pathname.startsWith(item.href));
        return (
          <Link
            key={item.href}
            href={item.href}
            onClick={onNavigate}
            aria-current={active ? "page" : undefined}
            className={`relative flex items-center gap-3 rounded-md px-3 py-2 text-sm transition-colors ${
              active ? "bg-sidebar-active font-medium text-white" : "text-sidebar-muted hover:bg-sidebar-hover hover:text-sidebar-text"
            }`}
          >
            {active && <span aria-hidden className="absolute inset-y-1.5 left-0 w-0.5 rounded-full bg-ochre" />}
            <NavIcon name={item.icon} />
            {item.label}
          </Link>
        );
      })}
    </nav>
  );
}

function ActiveNav({ onNavigate }: { onNavigate?: () => void }) {
  return <NavLinks pathname={usePathname()} onNavigate={onNavigate} />;
}

function DataStatus() {
  const [online, setOnline] = useState<boolean | null>(null);
  useEffect(() => {
    const controller = new AbortController();
    getHealth(controller.signal)
      .then((h) => setOnline(h.database === "ok"))
      .catch(() => !controller.signal.aborted && setOnline(false));
    return () => controller.abort();
  }, []);
  return (
    <div className="space-y-2 border-t border-white/10 pt-4 text-xs text-sidebar-muted">
      <p>
        Sources: <span className="text-sidebar-text">FAOSTAT</span> producer prices (FAO) and{" "}
        <span className="text-sidebar-text">WFP</span> market prices
      </p>
      <p className="flex items-center gap-2">
        <span
          aria-hidden
          className={`size-1.5 rounded-full ${online === null ? "bg-sidebar-muted" : online ? "bg-emerald-400" : "bg-red-400"}`}
        />
        {online === null ? "Checking data service" : online ? "Data service online" : "Data service unavailable"}
      </p>
    </div>
  );
}

function SidebarBody({ onNavigate }: { onNavigate?: () => void }) {
  return (
    <div className="flex h-full flex-col gap-6 px-4 py-5">
      <ProductSearch onDone={onNavigate} />
      {/* The pathname is request data on dynamic routes, so the active state streams in. */}
      <Suspense fallback={<NavLinks pathname={null} />}>
        <ActiveNav onNavigate={onNavigate} />
      </Suspense>
      <div className="mt-auto">
        <DataStatus />
      </div>
    </div>
  );
}

export function Sidebar() {
  const [open, setOpen] = useState(false);

  useEffect(() => {
    if (!open) return;
    const onKey = (event: KeyboardEvent) => event.key === "Escape" && setOpen(false);
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open]);

  return (
    <>
      {/* Desktop: a fixed column. */}
      <aside className="sticky top-0 hidden h-screen w-60 shrink-0 flex-col bg-sidebar lg:flex">
        <div className="px-5 pt-5">
          <Logo />
        </div>
        <SidebarBody />
      </aside>

      {/* Phone and tablet: a top bar with a menu. */}
      <header className="sticky top-0 z-30 flex h-14 items-center justify-between bg-sidebar px-4 lg:hidden">
        <Logo compact />
        <button
          type="button"
          onClick={() => setOpen(true)}
          aria-expanded={open}
          aria-controls="mobile-nav"
          className="rounded-md p-2 text-sidebar-text hover:bg-sidebar-hover"
        >
          <span className="sr-only">Open menu</span>
          <svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth={1.6} strokeLinecap="round" aria-hidden>
            <path d="M3 6h14M3 10h14M3 14h14" />
          </svg>
        </button>
      </header>
      {open && (
        <div className="fixed inset-0 z-40 lg:hidden">
          <button type="button" aria-label="Close menu" onClick={() => setOpen(false)} className="absolute inset-0 bg-black/40" />
          <div id="mobile-nav" role="dialog" aria-modal="true" aria-label="Menu" className="absolute inset-y-0 left-0 flex w-72 flex-col bg-sidebar">
            <div className="flex items-center justify-between px-5 pt-5">
              <Logo />
              <button type="button" onClick={() => setOpen(false)} className="rounded-md p-2 text-sidebar-text hover:bg-sidebar-hover">
                <span className="sr-only">Close menu</span>
                <svg width="18" height="18" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth={1.6} strokeLinecap="round" aria-hidden>
                  <path d="m5 5 10 10M15 5 5 15" />
                </svg>
              </button>
            </div>
            <SidebarBody onNavigate={() => setOpen(false)} />
          </div>
        </div>
      )}
    </>
  );
}
