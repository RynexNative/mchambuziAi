import { ExternalLink, LocateFixed, Sparkles } from "lucide-react";
import { useState } from "react";
import { errorText } from "../../../api/error-text";
import { useToast } from "../../../components/feedback/toast-context";
import { Badge } from "../../../components/ui/badge";
import { Button } from "../../../components/ui/button";
import { useLanguage } from "../../../i18n/use-language";
import { cn } from "../../../lib/cn";
import { fill } from "../../../lib/format";
import type { Match } from "../../../types/contracts";
import { SWATCH, VERDICT_TONE } from "./match-styles";
import { setAsideByAi, sourceLink } from "./report-model";

/** One match, side by side: the submitted passage and the source passage. */
export function MatchCard({
  match,
  sourceNumber,
  submittedText,
  selected,
  onShowInDocument,
  onSetExcluded,
}: {
  match: Match;
  sourceNumber: number | null;
  submittedText: string;
  selected: boolean;
  onShowInDocument: () => void;
  onSetExcluded: (match: Match, excluded: boolean) => Promise<void>;
}) {
  const { messages } = useLanguage();
  const text = messages.app.report;
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const link = sourceLink(match.source_type, match.source_ref);
  const percent = Math.round(match.similarity * 100);

  const toggle = async () => {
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
      id={`match-${match.id}`}
      className={cn(
        "scroll-mt-24 rounded-2xl bg-surface p-4 ring-1 transition-shadow",
        selected ? "shadow-lg ring-2 ring-brand-500" : "ring-line",
        match.excluded_by_user && "opacity-60",
      )}
    >
      <header className="flex flex-wrap items-center gap-2">
        {sourceNumber !== null && (
          <span className="flex size-6 items-center justify-center rounded-full bg-ink-950 text-xs font-bold text-white">
            {sourceNumber}
          </span>
        )}
        <Badge
          icon={
            <span
              aria-hidden="true"
              className={cn("size-2.5 rounded-sm ring-1", SWATCH[match.match_type])}
            />
          }
        >
          {messages.app.matchTypes[match.match_type]}
        </Badge>
        <Badge tone={VERDICT_TONE[match.verdict]}>
          {setAsideByAi(match) ? `${text.setAside}: ` : ""}
          {messages.app.verdicts[match.verdict]}
        </Badge>
        {match.excluded_by_user && <Badge tone="muted">{text.excluded}</Badge>}
        <span className="ml-auto text-xs text-ink-400">
          {match.match_type === "exact"
            ? fill(text.copiedShare, { percent })
            : fill(text.meaningSimilarity, { percent })}
        </span>
      </header>

      <div className="mt-3 grid gap-3 md:grid-cols-2">
        <section>
          <h4 className="mb-1 text-xs font-semibold text-ink-400">{text.submitted}</h4>
          <p className="rounded-xl bg-canvas p-3 font-serif text-sm leading-6 text-ink-800">
            {submittedText}
          </p>
        </section>
        <section>
          <h4 className="mb-1 truncate text-xs font-semibold text-ink-400">
            {text.source}: {match.source_title || messages.app.sourceTypes[match.source_type]}
          </h4>
          <p className="rounded-xl bg-tint p-3 font-serif text-sm leading-6 text-ink-800">
            {match.source_text}
          </p>
        </section>
      </div>

      {match.explanation && (
        <div className="mt-3 rounded-xl bg-canvas px-3 py-2 text-sm text-ink-600">
          <p className="mb-0.5 flex items-center gap-1.5 text-xs font-semibold text-ink-400">
            <Sparkles aria-hidden="true" className="size-3.5" />
            {text.aiExplanation}
            {match.confidence !== null &&
              ` · ${fill(text.aiConfidence, { percent: Math.round(match.confidence * 100) })}`}
          </p>
          {match.explanation}
        </div>
      )}

      <footer className="mt-3 flex flex-wrap items-center gap-2">
        <Button variant="ghost" size="xs" onClick={onShowInDocument}>
          <LocateFixed aria-hidden="true" className="size-3.5" />
          {text.jumpTo}
        </Button>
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
            <span className="px-1 text-xs text-ink-400">{text.localThesis}</span>
          )
        )}
        <Button variant="outline" size="xs" busy={busy} onClick={toggle} className="ml-auto">
          {match.excluded_by_user ? text.includeMatch : text.excludeMatch}
        </Button>
      </footer>
    </article>
  );
}
