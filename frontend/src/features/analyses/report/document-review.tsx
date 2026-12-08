import { useCallback, useEffect, useLayoutEffect, useRef, useState, type ReactNode } from "react";
import { useMessages } from "../../../i18n/use-language";
import { fill } from "../../../lib/format";
import { useMediaQuery } from "../../../lib/use-media-query";
import type { Match } from "../../../types/contracts";
import { CommentBalloon } from "./comment-balloon";
import { HighlightedDocument } from "./highlighted-document";
import { placeComments, scrollToPassage } from "./report-model";

const GAP = 10; // px between comments in the margin
const WIDE = "(min-width: 1024px)";

/**
 * The submitted document laid out as a page, with a comment in the margin for every flagged
 * passage, as in a word processor. On wide screens each comment sits level with its passage and
 * a line joins the open comment to it; on narrow screens the comments follow the page.
 */
export function DocumentReview({
  text,
  matches,
  commentNumber,
  sourceNumber,
  selectedId,
  onSelect,
  onSetExcluded,
  toolbar,
}: {
  text: string;
  /** In document order. */
  matches: Match[];
  commentNumber: (match: Match) => number | null;
  sourceNumber: (match: Match) => number | null;
  selectedId: string | null;
  onSelect: (id: string | null) => void;
  onSetExcluded: (match: Match, excluded: boolean) => Promise<void>;
  toolbar: ReactNode;
}) {
  const messages = useMessages().app.report;
  const wide = useMediaQuery(WIDE);
  const paperRef = useRef<HTMLElement>(null);
  const railRef = useRef<HTMLDivElement>(null);
  const lineRef = useRef<SVGPathElement>(null);
  const balloons = useRef(new Map<string, HTMLElement>());
  const [paperSize, setPaperSize] = useState("");

  // Re-place the comments when the page reflows (window width, fonts loading).
  useEffect(() => {
    const paper = paperRef.current;
    if (!paper) return;
    const observer = new ResizeObserver(([entry]) =>
      setPaperSize(
        `${Math.round(entry.contentRect.width)}x${Math.round(entry.contentRect.height)}`,
      ),
    );
    observer.observe(paper);
    return () => observer.disconnect();
  }, []);

  // Positions are written straight to the DOM: they depend on measured sizes, and setting state
  // here would render twice for every change.
  useLayoutEffect(() => {
    const rail = railRef.current;
    if (!wide || !rail) return;
    const base = rail.getBoundingClientRect().top;
    const anchors = matches.map((m) => {
      const mark = document.getElementById(`hl-${m.id}`);
      return mark ? mark.getBoundingClientRect().top - base : 0;
    });
    const elements = matches.map((m) => balloons.current.get(m.id));
    const heights = elements.map((el) => el?.offsetHeight ?? 0);
    const selected = matches.findIndex((m) => m.id === selectedId);
    const tops = placeComments(anchors, heights, selected, GAP);
    elements.forEach((el, i) => {
      if (el) el.style.top = `${tops[i]}px`;
    });
    const last = tops.length - 1;
    rail.style.minHeight = last >= 0 ? `${tops[last] + heights[last]}px` : "";
    const line = lineRef.current;
    if (line) {
      line.setAttribute(
        "d",
        selected >= 0 ? `M 0 ${anchors[selected] + 14} H 14 V ${tops[selected] + 18} H 28` : "",
      );
    }
  }, [matches, selectedId, wide, paperSize]);

  useEffect(() => {
    if (!selectedId) return;
    const close = (event: KeyboardEvent) => {
      if (event.key === "Escape") onSelect(null);
    };
    window.addEventListener("keydown", close);
    return () => window.removeEventListener("keydown", close);
  }, [selectedId, onSelect]);

  const register = useCallback(
    (id: string) => (el: HTMLElement | null) => {
      if (el) balloons.current.set(id, el);
      else balloons.current.delete(id);
    },
    [],
  );

  const selectFromPage = useCallback(
    (match: Match) => {
      onSelect(match.id);
      if (!wide) {
        document
          .getElementById(`match-${match.id}`)
          ?.scrollIntoView({ behavior: "smooth", block: "center" });
      }
    },
    [onSelect, wide],
  );

  const comments = matches.map((match) => (
    <CommentBalloon
      key={match.id}
      ref={register(match.id)}
      match={match}
      number={commentNumber(match)}
      sourceNumber={sourceNumber(match)}
      submittedText={text.slice(match.start_char, match.end_char)}
      open={selectedId === match.id}
      onOpen={() => {
        onSelect(match.id);
        scrollToPassage(match.id);
      }}
      onClose={() => onSelect(null)}
      onSetExcluded={onSetExcluded}
      floating={wide}
    />
  ));

  return (
    <section
      aria-label={messages.document}
      className="rounded-3xl bg-tint/70 p-3 ring-1 ring-line sm:p-6 lg:p-8"
    >
      <div className="mb-4 sm:mb-6">{toolbar}</div>
      <div className="lg:grid lg:grid-cols-[minmax(0,1fr)_18.5rem] lg:gap-10">
        <article
          ref={paperRef}
          className="rounded-[3px] bg-surface px-5 py-10 shadow-[0_1px_2px_rgb(30_20_60/0.06),0_18px_40px_-18px_rgb(30_20_60/0.25)] ring-1 ring-line sm:px-12 sm:py-14 xl:px-16"
        >
          <header className="mb-8 flex items-baseline justify-between gap-4 border-b border-line pb-3 text-xs text-ink-400">
            <span>{messages.page}</span>
            <span>
              {matches.length === 1
                ? messages.commentsCountOne
                : fill(messages.commentsCount, { count: matches.length })}
            </span>
          </header>
          <HighlightedDocument
            text={text}
            matches={matches}
            commentNumber={commentNumber}
            selectedId={selectedId}
            onSelect={selectFromPage}
          />
        </article>

        {wide ? (
          <div ref={railRef} aria-label={messages.comments} className="relative">
            <svg
              aria-hidden="true"
              className="pointer-events-none absolute top-0 -left-10 h-full w-10 overflow-visible"
            >
              <path
                ref={lineRef}
                className="fill-none stroke-brand-500"
                strokeWidth={1.5}
                strokeDasharray="3 3"
              />
            </svg>
            {comments}
          </div>
        ) : (
          <div aria-label={messages.comments} className="mt-5 flex flex-col gap-3">
            {comments}
          </div>
        )}
      </div>
    </section>
  );
}
