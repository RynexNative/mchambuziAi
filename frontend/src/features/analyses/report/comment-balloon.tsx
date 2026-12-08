import { Bot, ExternalLink, Sparkles, X } from "lucide-react";
import { useState, type CSSProperties, type Ref } from "react";
import { errorText } from "../../../api/error-text";
import { useToast } from "../../../components/feedback/toast-context";
import { Badge } from "../../../components/ui/badge";
import { Button } from "../../../components/ui/button";
import { useLanguage } from "../../../i18n/use-language";
import { cn } from "../../../lib/cn";
import { fill } from "../../../lib/format";
import type { Match } from "../../../types/contracts";
import { SWATCH, VERDICT_TONE } from "./match-styles";
import { setAsideByAi, sourceLink, wordCount } from "./report-model";

/** Left edge colour per match type, so a comment shows its kind at a glance. */
const EDGE: Record<Match["match_type"], string> = {
  exact: "before:bg-hl-exact-line",
  paraphrase: "before:bg-hl-paraphrase-line",
  translation: "before:bg-hl-translation-line",
};

/**
 * A margin comment for one passage, like a comment in a word processor. Closed, it shows who
 * wrote the note and its first lines; open, the source passage and the reviewer's actions.
 * Every passage has one: the AI's explanation when it reviewed the passage, otherwise a note
 * from the automatic check.
 */
export function CommentBalloon({
  match,
  number,
  sourceNumber,
  submittedText,
  open,
  onOpen,
  onClose,
  onSetExcluded,
  floating = false,
  style,
  ref,
}: {
  match: Match;
  number: number | null;
  sourceNumber: number | null;
  submittedText: string;
  open: boolean;
  onOpen: () => void;
  onClose: () => void;
  onSetExcluded: (match: Match, excluded: boolean) => Promise<void>;
  /** Placed by the margin layout (absolute) instead of in the normal flow. */
  floating?: boolean;
  style?: CSSProperties;
  ref?: Ref<HTMLElement>;
}) {
  const { messages } = useLanguage();
  const text = messages.app.report;
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const link = sourceLink(match.source_type, match.source_ref);
  const percent = Math.round(match.similarity * 100);
  const byAi = match.explanation !== null;
  const note = byAi
    ? match.explanation
    : match.match_type === "exact"
      ? fill(text.noteExact, { words: wordCount(submittedText) })
      : fill(text.noteUnreviewed, { percent });
  const sourceName = match.source_title || messages.app.sourceTypes[match.source_type];

  const toggleExcluded = async () => {
    setBusy(true);
    try {
      await onSetExcluded(match, !match.excluded_by_user);
      toast(match.excluded_by_user ? text.matchIncluded : text.matchExcluded);
    } catch (caught) {
      toast(errorText(caught, messages.app.states), "error");
    } finally {
      setBusy(false);
    }
  };

  return (
    <article
      ref={ref}
      id={`match-${match.id}`}
      style={style}
      aria-label={number !== null ? `${text.comments} ${number}` : text.comments}
      className={cn(
        "scroll-mt-28 overflow-hidden rounded-xl bg-surface text-sm ring-1 transition-[top,box-shadow,translate] duration-200 motion-reduce:transition-none",
        "before:absolute before:inset-y-0 before:left-0 before:w-1",
        EDGE[match.match_type],
        floating ? "absolute inset-x-0" : "relative",
        open
          ? "z-10 shadow-xl ring-brand-500 lg:-translate-x-3"
          : "shadow-sm ring-line hover:ring-brand-300",
        (match.excluded_by_user || setAsideByAi(match)) && !open && "opacity-60",
      )}
    >
      {/* The whole closed comment opens it; the actions inside stay separate buttons. */}
      <button
        type="button"
        onClick={open ? undefined : onOpen}
        aria-expanded={open}
        tabIndex={open ? -1 : 0}
        className={cn(
          "block w-full py-3 pr-3 pl-4 text-left focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-brand-500",
          open && "cursor-default",
        )}
      >
        <span className="flex items-center gap-2">
          <span
            className={cn(
              "flex h-5 min-w-5 items-center justify-center rounded-full px-1 text-[11px] font-bold ring-1",
              SWATCH[match.match_type],
              "text-ink-950",
            )}
          >
            {number ?? "–"}
          </span>
          <span className="flex min-w-0 items-center gap-1 text-xs font-semibold text-ink-950">
            {byAi ? (
              <Sparkles aria-hidden="true" className="size-3.5 shrink-0 text-brand-600" />
            ) : (
              <Bot aria-hidden="true" className="size-3.5 shrink-0 text-ink-400" />
            )}
            <span className="truncate">{byAi ? text.commentAi : text.commentAuto}</span>
          </span>
          <span className="ml-auto shrink-0 text-[11px] text-ink-400">
            {messages.app.matchTypes[match.match_type]}
          </span>
        </span>
        <span className={cn("mt-1.5 block leading-5 text-ink-800", !open && "line-clamp-3")}>
          {note}
        </span>
        <span className="mt-1.5 flex items-center gap-1.5 text-[11px] text-ink-400">
          {sourceNumber !== null && (
            <span className="shrink-0 font-bold text-ink-600">
              {fill(text.fromSource, { number: sourceNumber })}
            </span>
          )}
          <span className="truncate">{sourceName}</span>
        </span>
      </button>

      {open && (
        <div className="flex flex-col gap-3 border-t border-line px-4 pt-3 pb-3">
          <div className="flex flex-wrap gap-1.5">
            <Badge tone={VERDICT_TONE[match.verdict]}>
              {setAsideByAi(match) ? `${text.setAside}: ` : ""}
              {messages.app.verdicts[match.verdict]}
            </Badge>
            {match.excluded_by_user && <Badge tone="muted">{text.excluded}</Badge>}
          </div>
          <p className="text-xs text-ink-400">
            {match.match_type === "exact"
              ? fill(text.copiedShare, { percent })
              : fill(text.meaningSimilarity, { percent })}
            {byAi &&
              match.confidence !== null &&
              `. ${fill(text.aiConfidence, { percent: Math.round(match.confidence * 100) })}`}
          </p>
          <figure>
            <figcaption className="mb-1 text-xs font-semibold text-ink-400">
              {text.sourcePassage}
            </figcaption>
            <blockquote className="max-h-56 overflow-y-auto rounded-lg bg-tint px-3 py-2 font-serif text-[13px] leading-6 text-ink-800">
              {match.source_text}
            </blockquote>
          </figure>
          {byAi && <p className="text-[11px] text-ink-400">{text.aiExplanation}</p>}
          <div className="flex flex-wrap items-center gap-1.5">
            {link ? (
              <a
                href={link}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex h-8 items-center gap-1.5 rounded-full px-3 text-xs font-semibold text-brand-600 hover:bg-tint"
              >
                <ExternalLink aria-hidden="true" className="size-3.5" />
                {text.openSource}
              </a>
            ) : (
              match.source_type === "repository" && (
                <span className="px-1 text-[11px] text-ink-400">{text.localThesis}</span>
              )
            )}
            <Button
              variant="outline"
              size="xs"
              busy={busy}
              onClick={toggleExcluded}
              className="ml-auto"
            >
              {match.excluded_by_user ? text.includeMatch : text.excludeMatch}
            </Button>
            <button
              type="button"
              onClick={onClose}
              aria-label={text.closeComment}
              className="flex size-8 items-center justify-center rounded-full text-ink-400 hover:bg-tint hover:text-ink-950 focus-visible:outline-2 focus-visible:outline-brand-500"
            >
              <X aria-hidden="true" className="size-4" />
            </button>
          </div>
        </div>
      )}
    </article>
  );
}
