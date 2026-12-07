import { cn } from "../../lib/cn";

export type ButtonVariant = "primary" | "dark" | "light" | "outline" | "ghost" | "danger";
export type ButtonSize = "xs" | "sm" | "md";

const BASE =
  "inline-flex items-center justify-center gap-2 rounded-full font-semibold whitespace-nowrap transition-colors " +
  "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-500 " +
  "disabled:cursor-not-allowed disabled:opacity-60";

const VARIANTS: Record<ButtonVariant, string> = {
  primary: "bg-brand-600 text-white shadow-lg shadow-brand-600/30 hover:bg-brand-700",
  dark: "bg-ink-950 text-white hover:bg-ink-800",
  light: "bg-surface text-ink-950 shadow-sm hover:bg-tint",
  outline: "bg-surface text-ink-800 ring-1 ring-line hover:bg-tint",
  ghost: "text-ink-600 hover:bg-tint hover:text-ink-950",
  danger: "bg-danger-600 text-white hover:bg-danger-700",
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
