import type { ImportStatus, QualitySummary } from "@/lib/api";

/** The content column of every page. */
export function Page({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return <main className={`mx-auto w-full max-w-6xl flex-1 space-y-8 px-4 py-8 sm:px-8 lg:py-10 ${className}`}>{children}</main>;
}

export function Panel({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return (
    <div className={`rounded-md border border-line bg-surface-1 p-4 shadow-[0_1px_0_rgba(27,26,22,0.04)] sm:p-6 ${className}`}>
      {children}
    </div>
  );
}

export function Message({ title, children }: { title: string; children?: React.ReactNode }) {
  return (
    <Panel>
      <p className="font-medium">{title}</p>
      {children && <p className="mt-1 text-sm text-ink-2">{children}</p>}
    </Panel>
  );
}

export function Skeleton({ className, label }: { className: string; label: string }) {
  return <div className={`animate-pulse rounded-md bg-surface-2 ${className}`} role="status" aria-label={label} />;
}

export function Select({ id, label, value, onChange, disabled, children }: {
  id: string;
  label: string;
  value: string;
  onChange: (value: string) => void;
  disabled?: boolean;
  children: React.ReactNode;
}) {
  return (
    <div className="flex min-w-0 flex-1 flex-col gap-1.5">
      <label htmlFor={id} className="text-xs font-medium uppercase tracking-wide text-ink-3">{label}</label>
      <select
        id={id}
        value={value}
        disabled={disabled}
        onChange={(event) => onChange(event.target.value)}
        className="h-10 w-full rounded-md border border-line-strong bg-surface-1 px-3 text-sm text-ink hover:border-ink-3 disabled:opacity-60"
      >
        {children}
      </select>
    </div>
  );
}

export function PageHeader({ title, children, actions }: {
  title: string;
  children?: React.ReactNode;
  actions?: React.ReactNode;
}) {
  return (
    <header className="flex flex-col gap-4 border-b border-line pb-6 sm:flex-row sm:items-end sm:justify-between">
      <div className="max-w-2xl space-y-2">
        <h1 className="text-[28px] font-semibold leading-tight tracking-tight">{title}</h1>
        {children && <p className="text-[15px] leading-relaxed text-ink-2">{children}</p>}
      </div>
      {actions && <div className="flex shrink-0 flex-wrap gap-2">{actions}</div>}
    </header>
  );
}

/** A section title with an optional one-line description and a link or control on the right. */
export function SectionHeading({ id, title, children, action }: {
  id?: string;
  title: string;
  children?: React.ReactNode;
  action?: React.ReactNode;
}) {
  return (
    <div className="flex flex-wrap items-end justify-between gap-x-6 gap-y-1">
      <div className="max-w-3xl">
        <h2 id={id} className="text-base font-semibold tracking-tight">{title}</h2>
        {children && <p className="mt-0.5 text-sm text-ink-2">{children}</p>}
      </div>
      {action}
    </div>
  );
}

type Tone = "good" | "warning" | "critical" | "neutral";

const TONE_DOT: Record<Tone, string> = {
  good: "bg-emerald-500",
  warning: "bg-amber-500",
  critical: "bg-red-500",
  neutral: "bg-ink-3",
};

/** A status is always a dot plus a word, never colour alone. */
function Status({ tone, label }: { tone: Tone; label: string }) {
  return (
    <span className="inline-flex items-center gap-1.5 whitespace-nowrap text-sm">
      <span aria-hidden className={`size-2 shrink-0 rounded-full ${TONE_DOT[tone]}`} />
      {label}
    </span>
  );
}

const IMPORT_STATUS: Record<ImportStatus, [Tone, string]> = {
  succeeded: ["good", "Succeeded"],
  failed: ["critical", "Failed"],
  skipped: ["neutral", "Skipped"],
  running: ["neutral", "Running"],
};

export function ImportStatusBadge({ status }: { status: ImportStatus }) {
  const [tone, label] = IMPORT_STATUS[status] ?? ["neutral", status];
  return <Status tone={tone} label={label} />;
}

const VALIDATION_STATUS: Record<QualitySummary["validation_status"], [Tone, string]> = {
  passed: ["good", "Passed"],
  passed_with_warnings: ["warning", "Passed with warnings"],
  failed: ["critical", "Failed"],
};

export function ValidationBadge({ status }: { status: QualitySummary["validation_status"] }) {
  const [tone, label] = VALIDATION_STATUS[status] ?? ["neutral", status];
  return <Status tone={tone} label={label} />;
}

/** A row of headline figures sharing one bordered strip. */
export function StatStrip({ items }: { items: { label: string; value: string; detail?: string }[] }) {
  return (
    <dl className="grid grid-cols-2 gap-px overflow-hidden rounded-md border border-line bg-line lg:grid-cols-4">
      {items.map((item) => (
        <div key={item.label} className="bg-surface-1 px-4 py-4 sm:px-5">
          <dt className="text-xs font-medium uppercase tracking-wide text-ink-3">{item.label}</dt>
          <dd className="mt-1.5 text-2xl font-semibold tabular-nums tracking-tight">{item.value}</dd>
          {item.detail && <dd className="mt-1 truncate text-xs text-ink-3">{item.detail}</dd>}
        </div>
      ))}
    </dl>
  );
}
