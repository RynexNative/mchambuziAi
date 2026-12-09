import type { CSSProperties } from "react";
import { cn } from "../../lib/cn";

/** Relative widths of the text lines on each page size (paragraph ends are short). */
const LINES = {
  sm: [100, 92, 100, 86, 100, 58],
  lg: [100, 94, 100, 97, 62, 100, 91, 100, 96, 100, 74, 100, 88, 45],
} as const;

type Size = keyof typeof LINES;

/** How much of each line the share covers, filling lines in reading order. */
function coverage(lines: readonly number[], percent: number): number[] {
  const total = lines.reduce((sum, width) => sum + width, 0);
  const share = (Math.min(100, Math.max(0, percent)) / 100) * total;
  let before = 0;
  return lines.map((width) => {
    const covered = Math.min(width, Math.max(0, share - before));
    before += width;
    return covered;
  });
}

const SHAPE: Record<Size, string> = {
  sm: "h-10 w-8 justify-center gap-[3px] rounded-[5px] px-[5px]",
  // Lines spread over the whole page, like a double-spaced thesis.
  lg: "aspect-[4/5] w-full justify-between rounded-lg px-[13%] py-[13%] shadow-sm",
};
const LINE: Record<Size, string> = { sm: "h-[3px]", lg: "h-[5px]" };
/** Time the highlighter spends on one line. */
const LINE_MS: Record<Size, number> = { sm: 110, lg: 70 };

/**
 * A page that shows a share of a document.
 *
 * - `percent`: the similar share is drawn with a highlighter over the lines in reading order,
 *   on first paint; `delay` staggers several pages into one sweep.
 * - `reading`: an analysis is running; the lines read so far (`percent` = progress) are solid
 *   and a scan line moves down the page.
 *
 * Decorative: the number next to it carries the meaning. Motion stops under reduced motion.
 */
export function PageGlyph({
  percent,
  reading = false,
  delay = 0,
  size = "sm",
  className,
}: {
  percent: number;
  reading?: boolean;
  delay?: number;
  size?: Size;
  className?: string;
}) {
  const lines = LINES[size];
  const covers = coverage(lines, percent);
  return (
    <span
      aria-hidden="true"
      className={cn(
        "relative inline-flex shrink-0 flex-col overflow-hidden bg-surface ring-1 ring-line",
        SHAPE[size],
        className,
      )}
    >
      {lines.map((width, index) => {
        const covered = covers[index] ?? 0;
        return (
          <span
            key={index}
            className={cn("relative block shrink-0 rounded-full bg-line", LINE[size])}
            style={{ width: `${width}%` }}
          >
            {covered > 0 && (
              <span
                className={cn(
                  "absolute left-0 rounded-full",
                  reading
                    ? "inset-y-0 bg-ink-400"
                    : size === "lg"
                      ? "glyph-mark -inset-y-[2px] bg-brand-500/45"
                      : "glyph-mark inset-y-0 bg-brand-500",
                )}
                style={
                  {
                    width: `${(covered / width) * 100}%`,
                    animationDelay: `${delay + index * LINE_MS[size]}ms`,
                  } as CSSProperties
                }
              />
            )}
          </span>
        );
      })}
      {reading && <span className="glyph-scan" />}
    </span>
  );
}
