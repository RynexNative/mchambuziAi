import { memo, useMemo } from "react";
import { useMessages } from "../../../i18n/use-language";
import { cn } from "../../../lib/cn";
import type { Match } from "../../../types/contracts";
import { segmentText } from "../../documents/text-segments";
import { HIGHLIGHT } from "./match-styles";
import { countsTowardScore, strongestType } from "./report-model";

/**
 * The submitted text with matched passages highlighted. Each passage starts with the number of
 * its margin comment; clicking the highlight opens that comment. Overlapping matches show the
 * strongest type.
 */
export const HighlightedDocument = memo(function HighlightedDocument({
  text,
  matches,
  commentNumber,
  selectedId,
  onSelect,
}: {
  text: string;
  matches: Match[];
  commentNumber: (match: Match) => number | null;
  selectedId: string | null;
  onSelect: (match: Match) => void;
}) {
  const typeLabels = useMessages().app.matchTypes;
  const segments = useMemo(
    () =>
      segmentText(
        text,
        matches.map((m) => ({ start: m.start_char, end: m.end_char, value: m })),
      ),
    [text, matches],
  );
  const startsAt = useMemo(() => {
    const first = new Map<string, number>();
    for (const m of matches) first.set(m.id, m.start_char);
    return first;
  }, [matches]);

  return (
    <div className="font-serif text-[15.5px] leading-[1.9] whitespace-pre-wrap text-ink-800 hyphens-auto">
      {segments.map((segment) => {
        if (segment.covering.length === 0) return <span key={segment.start}>{segment.text}</span>;
        const type = strongestType(segment.covering) ?? "paraphrase";
        const primary = segment.covering.find((m) => m.match_type === type) ?? segment.covering[0];
        const isSelected = segment.covering.some((m) => m.id === selectedId);
        // Only excluded or set-aside matches here: shown, but they do not count.
        const muted = !segment.covering.some(countsTowardScore);
        const opening = segment.covering.filter((m) => startsAt.get(m.id) === segment.start);
        const numbers = opening.map(commentNumber).filter((n): n is number => n !== null);
        return (
          <span key={segment.start}>
            {opening.map((m) => (
              <span key={m.id} id={`hl-${m.id}`} className="scroll-mt-28" />
            ))}
            {numbers.length > 0 && (
              <sup
                className={cn(
                  "mr-0.5 rounded px-1 py-px font-sans text-[10px] font-bold",
                  isSelected ? "bg-brand-600 text-white" : "bg-tint text-brand-700",
                )}
              >
                {numbers.join(",")}
              </sup>
            )}
            <mark
              role="button"
              tabIndex={0}
              title={typeLabels[type]}
              onClick={() => onSelect(primary)}
              onKeyDown={(event) => {
                if (event.key === "Enter" || event.key === " ") {
                  event.preventDefault();
                  onSelect(primary);
                }
              }}
              className={cn(
                "cursor-pointer rounded-sm text-ink-950 underline decoration-2 underline-offset-4",
                HIGHLIGHT[type],
                muted && "bg-transparent decoration-1",
                isSelected && "outline-2 outline-offset-2 outline-brand-500",
              )}
            >
              {segment.text}
            </mark>
          </span>
        );
      })}
    </div>
  );
});
