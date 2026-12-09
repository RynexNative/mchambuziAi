import { useId } from "react";
import { brand } from "../../lib/brand";
import { cn } from "../../lib/cn";

/**
 * The Mchambuzi mark: an "M" drawn as two strokes, white and sky blue, that cross in the middle.
 * Where they cross the colours mix, the way two texts meet where a report finds a match. Kept in
 * step with public/favicon.svg and backend/app/reports/templates/mark.svg.
 */
export function LogoMark({ className }: { className?: string }) {
  const id = useId().replace(/:/g, "");
  const base = `${id}-base`;
  const sheen = `${id}-sheen`;
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 32 32"
      className={cn("size-8 shrink-0", className)}
      focusable="false"
    >
      <defs>
        <linearGradient id={base} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#6d4ff0" />
          <stop offset="1" stopColor="#2f6be0" />
        </linearGradient>
        <linearGradient id={sheen} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#fff" stopOpacity=".22" />
          <stop offset=".55" stopColor="#fff" stopOpacity="0" />
        </linearGradient>
      </defs>
      <rect width="32" height="32" rx="9" fill={`url(#${base})`} />
      <rect width="32" height="32" rx="9" fill={`url(#${sheen})`} />
      <g fill="none" strokeWidth="4.2" strokeLinecap="round" strokeLinejoin="round">
        <path d="M24 24V9L13 20" stroke="#9fd0ff" strokeOpacity=".9" />
        <path d="M8 24V9l11 11" stroke="#fff" strokeOpacity=".82" />
      </g>
    </svg>
  );
}

/** Mark + wordmark; links home. */
export function Logo() {
  return (
    <a
      href="/"
      className="group inline-flex items-center gap-2.5 text-[15px] font-bold tracking-tight whitespace-nowrap text-ink-950"
    >
      <LogoMark className="transition-transform duration-300 group-hover:-rotate-6 motion-reduce:transition-none" />
      <span>
        {brand.name} <span className="text-brand-500">{brand.suffix}</span>
      </span>
    </a>
  );
}
