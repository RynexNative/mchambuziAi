import { cn } from "../../lib/cn";

export type ButtonVariant = "primary" | "dark" | "light" | "outline" | "ghost" | "danger";
export type ButtonSize = "xs" | "sm" | "md";

const BASE =
  "inline-flex items-center justify-center gap-2 rounded-full font-semibold whitespace-nowrap " +
  "transition-[background-color,color,box-shadow,transform] duration-200 active:translate-y-px motion-reduce:transition-none " +
  "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-500 " +
  "disabled:cursor-not-allowed disabled:opacity-60";

const VARIANTS: Record<ButtonVariant, string> = {
  primary:
    "bg-linear-to-br from-[#6d4ff0] to-[#4a2fc9] text-white shadow-lg shadow-brand-600/30 " +
    "hover:-translate-y-0.5 hover:shadow-xl hover:shadow-brand-600/40",
  dark: "bg-inverse text-on-inverse shadow-sm hover:-translate-y-0.5 hover:bg-inverse/90 hover:shadow-lg",
  light: "bg-surface text-ink-950 shadow-sm hover:bg-tint hover:text-brand-700",
  outline:
    "bg-surface text-ink-800 ring-1 ring-line hover:bg-tint/60 hover:text-brand-700 hover:ring-brand-300",
  ghost: "text-ink-600 hover:bg-tint hover:text-brand-700",
  danger: "bg-danger-600 text-on-inverse hover:bg-danger-700 hover:shadow-md",
};

const SIZES: Record<ButtonSize, string> = {
  xs: "h-8 px-3 text-xs",
  sm: "h-9 px-4 text-sm",
  md: "h-12 px-5 text-sm",
};

/** Class names for anything that should look like a button (`<button>` or `<a>`). */
export function buttonClasses(variant: ButtonVariant, size: ButtonSize = "md"): string {
  return cn(BASE, VARIANTS[variant], SIZES[size]);
}
