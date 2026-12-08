import type { LucideIcon } from "lucide-react";
import { Card } from "../ui/card";

/** One headline number with an icon and an optional note under it. */
export function Tile({
  icon: Icon,
  label,
  value,
  note,
}: {
  icon: LucideIcon;
  label: string;
  value: string;
  note?: string;
}) {
  return (
    <Card className="flex items-start gap-3 p-4 sm:gap-4 sm:p-5">
      <span className="flex size-10 shrink-0 items-center justify-center rounded-xl bg-tint text-brand-600">
        <Icon aria-hidden="true" className="size-5" />
      </span>
      <div>
        <p className="text-sm text-ink-400">{label}</p>
        <p className="font-display text-3xl leading-tight sm:text-4xl text-ink-950">{value}</p>
        {note && <p className="text-xs text-ink-400">{note}</p>}
      </div>
    </Card>
  );
}
