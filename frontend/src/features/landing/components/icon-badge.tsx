import type { LucideIcon } from "lucide-react";

/** Outlined square holding a small icon, used before short feature texts. */
export function IconBadge({ icon: Icon }: { icon: LucideIcon }) {
  return (
    <span
      aria-hidden="true"
      className="inline-flex size-9 shrink-0 items-center justify-center rounded-xl text-brand-600 ring-1 ring-line"
    >
      <Icon className="size-4" />
    </span>
  );
}
