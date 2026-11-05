import Link from "next/link";

const STEPS = [
  {
    title: "Collected",
    body: "Prices come from FAOSTAT, the UN Food and Agriculture Organization's public statistics. The file is downloaded once and kept locally.",
  },
  {
    title: "Checked",
    body: "Every row is tested. Rows with a zero, missing or duplicate price are rejected and the reason is recorded. Indexes and grouped items are left out.",
  },
  {
    title: "Stored",
    body: "Clean prices go into a database, kept apart by currency and by yearly or monthly reporting so different kinds are never mixed.",
  },
  {
    title: "Explored",
    body: "The pages on this site read from that database. Every chart and table names its source.",
  },
];

const PAGES = [
  { href: "/analysis", title: "Price analysis", question: "How has one product's price changed in one country?" },
  { href: "/compare", title: "Compare", question: "How do up to five countries compare for one product?" },
  { href: "/commodities", title: "Products", question: "What products are there, and which countries report each one?" },
  { href: "/markets", title: "Countries", question: "Which products does one country report, and for which years?" },
  { href: "/datasets", title: "Data sources", question: "Where did the data come from, and how did the import go?" },
];

export function HowItWorks() {
  return (
    <section id="how-it-works" aria-labelledby="how-heading" className="scroll-mt-20 space-y-6 rounded-md border border-line bg-surface-1 p-5 sm:p-7">
      <div className="max-w-3xl space-y-2">
        <h2 id="how-heading" className="text-lg font-semibold tracking-tight">How MarketLens works</h2>
        <p className="text-sm text-ink-2">
          Each price is a <strong className="font-medium text-ink">producer price</strong>: what farmers in a country
          were paid, on average, for a tonne of a product in a year or a month. For example, in the current data:
          &ldquo;farmers in Kenya were paid 437 US dollars per tonne of maize in 2023&rdquo;.
        </p>
      </div>

      <ol className="grid grid-cols-1 gap-x-8 gap-y-5 border-y border-line py-6 sm:grid-cols-2 lg:grid-cols-4">
        {STEPS.map((step, i) => (
          <li key={step.title} className="flex gap-3">
            <span aria-hidden className="mt-px font-mono text-sm font-medium text-ochre-ink">{String(i + 1).padStart(2, "0")}</span>
            <div>
              <p className="text-sm font-semibold">{step.title}</p>
              <p className="mt-1 text-sm leading-relaxed text-ink-2">{step.body}</p>
            </div>
          </li>
        ))}
      </ol>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="space-y-2 text-sm">
          <h3 className="font-medium">What is a &ldquo;market&rdquo;?</h3>
          <p className="text-ink-2">
            In this data a market is a <strong className="font-medium text-ink">whole country</strong>, and its price
            is the national average. Later sources will add individual city markets alongside them.
          </p>
          <h3 className="pt-2 font-medium">Why do some pages say &ldquo;US dollars only&rdquo;?</h3>
          <p className="text-ink-2">
            Countries report in US dollars and in their own currency. A dollar means the same thing everywhere, so
            only US dollar prices are compared between countries. Local-currency prices are shown within one country,
            where they are useful for spotting trends and seasons.
          </p>
        </div>
        <div className="space-y-2 text-sm">
          <h3 className="font-medium">Which page answers what</h3>
          <ul className="divide-y divide-line rounded-md border border-line">
            {PAGES.map((page) => (
              <li key={page.href}>
                <Link href={page.href} className="flex items-baseline gap-3 px-3 py-2 hover:bg-surface-2">
                  <span className="w-28 shrink-0 font-medium text-accent">{page.title}</span>
                  <span className="text-ink-2">{page.question}</span>
                </Link>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </section>
  );
}
