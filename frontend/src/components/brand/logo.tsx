import { SearchCheck } from "lucide-react";
import { brand } from "../../lib/brand";
import { cn } from "../../lib/cn";

export function LogoMark({ className }: { className?: string }) {
  return (
    <span
      aria-hidden="true"
      className={cn(
        "inline-flex size-8 items-center justify-center rounded-lg bg-linear-to-br from-brand-500 to-sky-500 text-white",
        className,
      )}
    >
      <SearchCheck className="size-4.5" strokeWidth={2.5} />
    </span>
  );
}

/** Mark + wordmark; links home. */
export function Logo() {
  return (
    <a
      href="/"
      className="inline-flex items-center gap-2 text-[15px] font-bold whitespace-nowrap text-ink-950"
    >
      <LogoMark />
      <span>
        {brand.name} <span className="text-brand-500">{brand.suffix}</span>
      </span>
    </a>
  );
}
