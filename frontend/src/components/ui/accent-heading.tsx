import { cn } from "../../lib/cn";

/** Heading text with one emphasised word (italic, brand colour), in any word order. */
export interface AccentText {
  before: string;
  accent: string;
  after: string;
}

interface AccentHeadingProps {
  text: AccentText;
  as?: "h1" | "h2";
  className?: string;
  accentClassName?: string;
}

export function AccentHeading({
  text,
  as: Tag = "h2",
  className,
  accentClassName = "text-brand-500",
}: AccentHeadingProps) {
  return (
    <Tag className={cn("font-display leading-[0.95] tracking-tight", className)}>
      {text.before} <em className={accentClassName}>{text.accent}</em>
      {text.after && ` ${text.after}`}
    </Tag>
  );
}
