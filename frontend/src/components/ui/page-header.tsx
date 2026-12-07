import type { ReactNode } from "react";

/** Title row at the top of every app page. */
export function PageHeader({
  title,
  lead,
  actions,
  back,
}: {
  title: ReactNode;
  lead?: ReactNode;
  actions?: ReactNode;
  back?: ReactNode;
}) {
  return (
    <header className="mb-6 flex flex-wrap items-end justify-between gap-4">
      <div className="min-w-0 max-w-3xl">
        {back && <div className="mb-2">{back}</div>}
        <h1 className="font-display text-3xl leading-tight text-ink-950 sm:text-4xl">{title}</h1>
        {lead && <p className="mt-2 text-sm leading-relaxed text-ink-600">{lead}</p>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </header>
  );
}
