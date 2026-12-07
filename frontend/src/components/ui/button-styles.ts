import { cn } from "../../lib/cn";

export type ButtonVariant = "primary" | "dark" | "light";
export type ButtonSize = "sm" | "md";

const BASE =
  "inline-flex items-center justify-center gap-2 rounded-full font-semibold whitespace-nowrap transition-colors " +
  "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-500 " +
  "disabled:cursor-not-allowed disabled:opacity-60";

const VARIANTS: Record<ButtonVariant, string> = {
  primary: "bg-brand-600 text-white shadow-lg shadow-brand-600/30 hover:bg-brand-700",
  dark: "bg-ink-950 text-white hover:bg-ink-800",
  light: "bg-surface text-ink-950 shadow-sm hover:bg-tint",
};

const SIZES: Record<ButtonSize, string> = {
  sm: "h-9 px-4 text-sm",
  md: "h-12 px-5 text-sm",
};

/** Class names for anything that should look like a button (`<button>` or `<a>`). */
export function buttonClasses(variant: ButtonVariant, size: ButtonSize = "md"): string {
  return cn(BASE, VARIANTS[variant], SIZES[size]);
}
