import { useCallback, useMemo, useState } from "react";
import { ErrorState, LoadingState } from "../../../components/feedback/states";
import { Button } from "../../../components/ui/button";
import { Card, CardHeader } from "../../../components/ui/card";
import { useMessages } from "../../../i18n/use-language";
import { cn } from "../../../lib/cn";
import type { Analysis, Match, MatchType } from "../../../types/contracts";
import { CoveragePanel } from "./coverage-panel";
import { HighlightedDocument } from "./highlighted-document";
import { MatchCard } from "./match-card";
import { SWATCH } from "./match-styles";
import {
  countsTowardScore,
  setAsideByAi,
  sourceKey,
  sourceRows,
  type SourceKey,
} from "./report-model";
import { ScoreSummary } from "./score-summary";
import { SourceList } from "./source-list";
import { useReport } from "./use-report";

const LEGEND: MatchType[] = ["exact", "paraphrase", "translation"];

function scrollToElement(id: string) {
  document.getElementById(id)?.scrollIntoView({ behavior: "smooth", block: "center" });
}

/** Summary, highlighted document and source / passage panel for a completed analysis. */
export function ReportView({ analysis }: { analysis: Analysis }) {
  const text = useMessages().app;
  const { data, error, reload, setMatchExcluded, setSourceExcluded, includeAll } =
    useReport(analysis);
  const [focused, setFocused] = useState<SourceKey | null>(null);
  const [showSetAside, setShowSetAside] = useState(false);
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const sources = useMemo(() => (data ? sourceRows(data.report, data.matches) : []), [data]);
  const numberOf = useMemo(() => new Map(sources.map((s) => [s.key, s.number])), [sources]);
  const sourceNumber = useCallback((m: Match) => numberOf.get(sourceKey(m)) ?? null, [numberOf]);

  const inFocus = useCallback(
    (m: Match) => focused === null || sourceKey(m) === focused,
    [focused],
  );
  const highlighted = useMemo(
    () =>
      (data?.matches ?? []).filter(
        (m) => inFocus(m) && (countsTowardScore(m) || (showSetAside && setAsideByAi(m))),
      ),
    [data, inFocus, showSetAside],
  );
  const passages = useMemo(
    () =>
      (data?.matches ?? [])
        .filter((m) => inFocus(m) && (showSetAside || !setAsideByAi(m)))
        .sort((a, b) => a.start_char - b.start_char),
    [data, inFocus, showSetAside],
  );

  const selectFromDocument = useCallback((m: Match) => {
    setSelectedId(m.id);
    scrollToElement(`match-${m.id}`);
  }, []);

  if (error) return <ErrorState error={error} onRetry={reload} />;
  if (!data) return <LoadingState />;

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

      <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,1.25fr)_minmax(0,1fr)]">
        <Card>
          <CardHeader
            title={text.report.document}
            actions={
              <ul className="flex flex-wrap gap-3 text-xs text-ink-600">
                {LEGEND.map((type) => (
                  <li key={type} className="flex items-center gap-1.5">
                    <span
                      aria-hidden="true"
                      className={cn("size-3 rounded-sm ring-1", SWATCH[type])}
                    />
                    {text.matchTypes[type]}
                  </li>
                ))}
              </ul>
            }
          />
          <div className="max-h-[80vh] overflow-y-auto px-6 py-5">
            <HighlightedDocument
              text={data.text}
              matches={highlighted}
              sourceNumber={sourceNumber}
              selectedId={selectedId}
              onSelect={selectFromDocument}
            />
          </div>
        </Card>

        <div className="flex flex-col gap-6">
          <Card>
            <CardHeader title={text.report.sources} />
            <SourceList
              sources={sources}
              focused={focused}
              onFocus={setFocused}
              onSetExcluded={setSourceExcluded}
            />
          </Card>
          <section aria-label={text.report.passages} className="flex flex-col gap-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-base font-semibold text-ink-950">
                {text.report.passages} ({passages.length})
              </h2>
              <Button
                variant="ghost"
                size="xs"
                aria-pressed={showSetAside}
                onClick={() => setShowSetAside((v) => !v)}
              >
                {showSetAside ? text.report.hideAll : text.report.showAll}
              </Button>
            </div>
            <div className="flex max-h-[80vh] flex-col gap-3 overflow-y-auto pr-1">
              {passages.length === 0 && (
                <p className="text-sm text-ink-600">{text.report.noPassages}</p>
              )}
              {passages.map((match) => (
                <MatchCard
                  key={match.id}
                  match={match}
                  sourceNumber={sourceNumber(match)}
                  submittedText={data.text.slice(match.start_char, match.end_char)}
                  selected={selectedId === match.id}
                  onShowInDocument={() => {
                    setSelectedId(match.id);
                    scrollToElement(`hl-${match.id}`);
                  }}
                  onSetExcluded={setMatchExcluded}
                />
              ))}
            </div>
          </section>
        </div>
      </div>
    </div>
  );
}
