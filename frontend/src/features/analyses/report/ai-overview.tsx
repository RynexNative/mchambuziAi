import { Sparkles } from "lucide-react";
import type { ReactNode } from "react";
import { useMessages } from "../../../i18n/use-language";
import { fill } from "../../../lib/format";
import type { ReportSummary } from "./summary";

/** "passage 3" / "kifungu 3" in the AI's text become links to that comment. */
const PASSAGE_REF = /\b(passages?|vifungu|kifungu)\s+(\d+)/gi;

function linkPassages(
  line: string,
  exists: (n: number) => boolean,
  open: (n: number) => void,
): ReactNode[] {
  const parts: ReactNode[] = [];
  let last = 0;
  for (const found of line.matchAll(PASSAGE_REF)) {
    const number = Number(found[2]);
    const at = found.index ?? 0;
    if (!exists(number)) continue;
    parts.push(line.slice(last, at));
    parts.push(
      <button
        key={at}
        type="button"
        onClick={() => open(number)}
        className="rounded font-semibold text-brand-700 underline decoration-brand-300 underline-offset-2 hover:decoration-brand-600 focus-visible:outline-2 focus-visible:outline-brand-500"
      >
        {found[0]}
      </button>,
    );
    last = at + found[0].length;
  }
  parts.push(line.slice(last));
  return parts;
}

/**
 * The AI's note on the whole document, written like a reviewer's cover note. It says who wrote
 * it, from what, and whether the reviewer has changed the score since.
 */
export function AiOverview({
  summary,
  currentPercent,
  hasComment,
  onOpenComment,
}: {
  summary: ReportSummary | null;
  currentPercent: number;
  hasComment: (number: number) => boolean;
  onOpenComment: (number: number) => void;
}) {
  const text = useMessages().app.report;

  const fallback =
    summary === null
      ? text.overviewOld
      : summary.status === "not_needed"
        ? text.overviewNone
        : summary.status === "unavailable"
          ? text.overviewUnavailable
          : summary.status === "invalid" || !summary.overview
            ? text.overviewInvalid
            : null;

  const changed =
    summary?.similarityPercent != null &&
    Math.abs(summary.similarityPercent - currentPercent) >= 0.05;

  return (
    <section
      aria-labelledby="ai-overview-title"
      className="relative overflow-hidden rounded-2xl bg-surface ring-1 ring-line"
    >
      <span aria-hidden="true" className="absolute inset-y-0 left-0 w-1 bg-brand-500" />
      <div className="flex flex-col gap-4 py-5 pr-6 pl-7">
        <header className="flex items-center gap-3">
          <span className="flex size-9 shrink-0 items-center justify-center rounded-full bg-inverse text-on-inverse">
            <Sparkles aria-hidden="true" className="size-4" />
          </span>
          <div className="min-w-0">
            <h2 id="ai-overview-title" className="text-base font-semibold text-ink-950">
              {text.overviewTitle}
            </h2>
            <p className="text-xs text-ink-400">{text.commentAi}</p>
          </div>
        </header>

        {fallback ? (
          <p className="text-sm leading-6 text-ink-600">{fallback}</p>
        ) : (
          summary && (
            <>
              <p className="max-w-[68ch] text-[15px] leading-7 text-ink-800">
                {linkPassages(summary.overview ?? "", hasComment, onOpenComment)}
              </p>
              {summary.points.length > 0 && (
                <ul className="flex max-w-[68ch] flex-col gap-2">
                  {summary.points.map((point) => (
                    <li key={point} className="flex gap-3 text-sm leading-6 text-ink-800">
                      <span
                        aria-hidden="true"
                        className="mt-2 size-2 shrink-0 rotate-45 rounded-[2px] bg-brand-500"
                      />
                      <span>{linkPassages(point, hasComment, onOpenComment)}</span>
                    </li>
                  ))}
                </ul>
              )}
              <p className="max-w-[68ch] text-xs leading-5 text-ink-400">
                {fill(text.overviewNote, { model: summary.model ?? "AI" })}
                {changed &&
                  summary.similarityPercent !== null &&
                  ` ${fill(text.overviewChanged, { percent: summary.similarityPercent.toFixed(1) })}`}
              </p>
            </>
          )
        )}
      </div>
    </section>
  );
}
