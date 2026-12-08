import { useCallback, useMemo, useState } from "react";
import { ErrorState, LoadingState } from "../../../components/feedback/states";
import { Button } from "../../../components/ui/button";
import { Card, CardHeader } from "../../../components/ui/card";
import { useMessages } from "../../../i18n/use-language";
import { cn } from "../../../lib/cn";
import type { Analysis, Match, MatchType } from "../../../types/contracts";
import { AiOverview } from "./ai-overview";
import { CoveragePanel } from "./coverage-panel";
import { DocumentReview } from "./document-review";
import { SWATCH } from "./match-styles";
import {
  commentNumbers,
  countsTowardScore,
  scrollToPassage,
  setAsideByAi,
  sourceKey,
  sourceRows,
  type SourceKey,
} from "./report-model";
import { ScoreSummary } from "./score-summary";
import { SourceList } from "./source-list";
import { readSummary } from "./summary";
import { useReport } from "./use-report";

const LEGEND: MatchType[] = ["exact", "paraphrase", "translation"];

/**
 * A completed analysis: the score, the AI's overview of the whole document, the sources, and
 * the document itself as a page with a margin comment on every flagged passage.
 */
export function ReportView({ analysis }: { analysis: Analysis }) {
  const text = useMessages().app;
  const { data, error, reload, setMatchExcluded, setSourceExcluded, includeAll } =
    useReport(analysis);
  const [focused, setFocused] = useState<SourceKey | null>(null);
  const [showSetAside, setShowSetAside] = useState(false);
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const summary = useMemo(() => readSummary(analysis.config_snapshot), [analysis]);
  const sources = useMemo(() => (data ? sourceRows(data.report, data.matches) : []), [data]);
  const sourceNumbers = useMemo(() => new Map(sources.map((s) => [s.key, s.number])), [sources]);
  const sourceNumber = useCallback(
    (m: Match) => sourceNumbers.get(sourceKey(m)) ?? null,
    [sourceNumbers],
  );
  const numbers = useMemo(() => commentNumbers(data?.matches ?? []), [data]);
  const commentNumber = useCallback((m: Match) => numbers.get(m.id) ?? null, [numbers]);

  /** Shown on the page: what counts, what the reviewer excluded, and on request what the AI set aside. */
  const shown = useMemo(
    () =>
      (data?.matches ?? [])
        .filter(
          (m) =>
            (focused === null || sourceKey(m) === focused) &&
            (countsTowardScore(m) || m.excluded_by_user || (showSetAside && setAsideByAi(m))),
        )
        .sort((a, b) => a.start_char - b.start_char || a.end_char - b.end_char),
    [data, focused, showSetAside],
  );

  const byNumber = useMemo(() => {
    const ids = new Map<number, string>();
    for (const [id, number] of numbers) ids.set(number, id);
    return ids;
  }, [numbers]);

  const openComment = useCallback(
    (number: number) => {
      const id = byNumber.get(number);
      if (!id) return;
      setFocused(null); // the comment may belong to another source than the one in focus
      setSelectedId(id);
      // After the page has rendered the passage.
      requestAnimationFrame(() => scrollToPassage(id));
    },
    [byNumber],
  );

  if (error) return <ErrorState error={error} onRetry={reload} />;
  if (!data) return <LoadingState />;

  const toolbar = (
    <div className="flex flex-wrap items-center justify-between gap-3">
      <ul className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-ink-600">
        {LEGEND.map((type) => (
          <li key={type} className="flex items-center gap-1.5">
            <span aria-hidden="true" className={cn("size-3 rounded-sm ring-1", SWATCH[type])} />
            {text.matchTypes[type]}
          </li>
        ))}
      </ul>
      <div className="flex flex-wrap items-center gap-2">
        {focused !== null && (
          <Button variant="outline" size="xs" onClick={() => setFocused(null)}>
            {text.report.allSources}
          </Button>
        )}
        <Button
          variant="ghost"
          size="xs"
          aria-pressed={showSetAside}
          onClick={() => setShowSetAside((v) => !v)}
        >
          {showSetAside ? text.report.hideAll : text.report.showAll}
        </Button>
      </div>
    </div>
  );

  return (
    <div className="flex flex-col gap-6">
      <div className="grid gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2">
          <ScoreSummary
            analysisId={analysis.id}
            report={data.report}
            matches={data.matches}
            onIncludeAll={includeAll}
          />
        </div>
        <CoveragePanel snapshot={analysis.config_snapshot} />
      </div>

      <div className="grid items-start gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2">
          <AiOverview
            summary={summary}
            currentPercent={data.report.similarity_percent}
            hasComment={(n) => byNumber.has(n)}
            onOpenComment={openComment}
          />
        </div>
        <Card>
          <CardHeader title={text.report.sources} />
          <SourceList
            sources={sources}
            focused={focused}
            onFocus={setFocused}
            onSetExcluded={setSourceExcluded}
          />
        </Card>
      </div>

      <DocumentReview
        text={data.text}
        matches={shown}
        commentNumber={commentNumber}
        sourceNumber={sourceNumber}
        selectedId={selectedId}
        onSelect={setSelectedId}
        onSetExcluded={setMatchExcluded}
        toolbar={toolbar}
      />
    </div>
  );
}
