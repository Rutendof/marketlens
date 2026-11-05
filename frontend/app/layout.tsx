import type { Metadata } from "next";
import { IBM_Plex_Mono, IBM_Plex_Sans } from "next/font/google";
import Link from "next/link";

import { Sidebar } from "@/components/shell/Sidebar";

import "./globals.css";

const plexSans = IBM_Plex_Sans({
  variable: "--font-plex-sans",
  subsets: ["latin", "latin-ext"],
  weight: ["400", "500", "600", "700"],
});

const plexMono = IBM_Plex_Mono({
  variable: "--font-plex-mono",
  subsets: ["latin"],
  weight: ["400", "500"],
});

export const metadata: Metadata = {
  title: "MarketLens",
  description: "What farmers around the world are paid for their crops, from public UN data.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${plexSans.variable} ${plexMono.variable} h-full antialiased`}>
      <body className="min-h-full lg:flex">
        <Sidebar />
        <div className="flex min-h-screen min-w-0 flex-1 flex-col">
          {children}
          <footer className="mt-auto border-t border-line px-4 py-5 text-xs text-ink-3 sm:px-8">
            <div className="mx-auto flex max-w-6xl flex-col gap-1 sm:flex-row sm:justify-between">
              <p>A learning project. Prices are historical records from public datasets, not current market prices.</p>
              <p>
                Photos from Wikimedia Commons ·{" "}
                <Link href="/credits" className="underline hover:text-ink">Photo credits</Link>
              </p>
            </div>
          </footer>
        </div>
      </body>
    </html>
  );
}
