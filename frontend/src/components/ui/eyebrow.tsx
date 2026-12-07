import type { ReactNode } from "react";
import { cn } from "../../lib/cn";

/** Small spaced capitals above a heading. */
export function Eyebrow({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <p className={cn("text-[11px] font-semibold tracking-[0.2em] uppercase", className)}>
      {children}
    </p>
  );
}
