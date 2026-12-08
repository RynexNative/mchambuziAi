import { ArrowRight, Play } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router";
import { PageGlyph } from "../../components/stats/page-glyph";
import { Button } from "../../components/ui/button";
import { Card, CardHeader } from "../../components/ui/card";
import { useLanguage } from "../../i18n/use-language";
import { fill, formatPercent, formatRelative } from "../../lib/format";
import { routes } from "../../lib/routes";
import type { DashboardAnalysis, DashboardDocument } from "../../types/accounts";
import { AnalysisStatusBadge } from "../analyses/analysis-labels";
import { stageLabel } from "../analyses/analysis-stages";
import { StartAnalysisDialog } from "../analyses/start-analysis-dialog";
import { SCORE_TONE } from "../analyses/report/match-styles";

const linkClass = "font-medium text-ink-950 hover:text-brand-600 hover:underline";

/** Analyses that are queued or running, each with its live progress. */
export function RunningAnalyses({ items }: { items: DashboardAnalysis[] }) {
  const { messages } = useLanguage();
  const text = messages.app.dashboard;
  return (
    <Card>
      <CardHeader title={text.inProgress} />
      <ul className="divide-y divide-line">
        {items.map((item) => (
          <li key={item.analysis_id} className="flex gap-4 px-5 py-4">
            <PageGlyph percent={item.progress} reading className="mt-0.5" />
            <div className="min-w-0 flex-1">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <Link to={routes.analysis(item.analysis_id)} className={linkClass}>
                  {item.document_title}
                </Link>
                <AnalysisStatusBadge status={item.status} />
              </div>
              <div className="mt-2 flex items-center justify-between gap-4 text-sm text-ink-600">
                <span aria-live="polite">{stageLabel(item, messages.app.progress.stages)}</span>
                <span className="text-ink-400 tabular-nums">{item.progress}%</span>
              </div>
              <div
                role="progressbar"
                aria-label={item.document_title}
                aria-valuemin={0}
                aria-valuemax={100}
                aria-valuenow={item.progress}
                className="mt-2 h-1.5 overflow-hidden rounded-full bg-tint"
              >
                <div
                  className="h-full rounded-full bg-linear-to-r from-brand-600 to-sky-500 transition-[width] duration-700"
                  style={{ width: `${Math.max(3, item.progress)}%` }}
                />
              </div>
            </div>
          </li>
        ))}
      </ul>
    </Card>
  );
}

/**
 * The latest finished analyses as pages on a desk: each page is highlighted to its similarity
 * on load, one after another. Similarity is a share of the text, never a verdict.
 */
export function RecentReports({ items }: { items: DashboardAnalysis[] }) {
  const { messages, language } = useLanguage();
  const text = messages.app.dashboard;
  return (
    <Card>
      <CardHeader
        title={text.recent}
        actions={
          <Link
            to={routes.documents}
            className="text-sm font-medium text-brand-600 hover:underline"
          >
            {text.seeAll}
          </Link>
        }
      />
      {items.length === 0 ? (
        <p className="px-5 py-8 text-center text-sm text-ink-400">{text.recentEmpty}</p>
      ) : (
        <>
          <ul className="grid grid-cols-2 gap-x-4 gap-y-6 px-5 py-5 sm:grid-cols-3 xl:grid-cols-5">
            {items.map((item, index) => (
              <li key={item.analysis_id} className="min-w-0">
                <Link
                  to={routes.analysis(item.analysis_id)}
                  className="group block rounded-xl focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-brand-500"
                >
                  <PageGlyph
                    size="lg"
                    percent={item.similarity_percent ?? 0}
                    delay={300 + index * 380}
                    className="transition-transform duration-200 group-hover:-translate-y-1 group-hover:shadow-md motion-reduce:transition-none"
                  />
                  <span className="mt-3 block font-display text-3xl leading-none text-ink-950">
                    {item.similarity_percent === null ? (
                      <AnalysisStatusBadge status={item.status} />
                    ) : (
                      <span className={SCORE_TONE}>
                        {formatPercent(item.similarity_percent, language)}
                        <span className="text-xl">%</span>
                      </span>
                    )}
                  </span>
                  <span className="mt-1.5 line-clamp-2 block text-sm font-medium text-ink-950 group-hover:text-brand-600 group-hover:underline">
                    {item.document_title}
                  </span>
                  <span className="mt-0.5 block text-xs text-ink-400">
                    {formatRelative(item.completed_at ?? item.created_at, language)}
                  </span>
                </Link>
              </li>
            ))}
          </ul>
          <p className="border-t border-line px-5 py-3 text-xs leading-relaxed text-ink-400">
            {text.similarityNote}
          </p>
        </>
      )}
    </Card>
  );
}

/** Documents that are ready but were never analysed, each with a Start button. */
export function WaitingDocuments({ items }: { items: DashboardDocument[] }) {
  const { messages, language } = useLanguage();
  const text = messages.app.dashboard;
  const navigate = useNavigate();
  const [starting, setStarting] = useState<string | null>(null);

  return (
    <Card>
      <CardHeader title={text.notAnalysed} />
      {items.length === 0 ? (
        <p className="px-5 py-8 text-center text-sm text-ink-400">{text.notAnalysedEmpty}</p>
      ) : (
        <ul className="divide-y divide-line">
          {items.map((item) => (
            <li
              key={item.document_id}
              className="flex items-center justify-between gap-3 px-5 py-3"
            >
              <div className="min-w-0">
                <Link
                  to={routes.document(item.document_id)}
                  className={`${linkClass} block truncate`}
                >
                  {item.title}
                </Link>
                <p className="text-xs text-ink-400">
                  {fill(text.uploaded, { when: formatRelative(item.created_at, language) })}
                </p>
              </div>
              <Button size="xs" variant="outline" onClick={() => setStarting(item.document_id)}>
                <Play aria-hidden="true" className="size-3.5" />
                {messages.app.document.startAnalysis}
              </Button>
            </li>
          ))}
        </ul>
      )}
      {starting && (
        <StartAnalysisDialog
          documentId={starting}
          onClose={() => setStarting(null)}
          onStarted={(analysis) => navigate(routes.analysis(analysis.id))}
        />
      )}
    </Card>
  );
}

/** First visit: three short steps and the Upload button. */
export function Welcome({ onUpload }: { onUpload: () => void }) {
  const messages = useLanguage().messages.app;
  const text = messages.dashboard;
  return (
    <Card className="p-6 sm:p-8">
      <h2 className="font-display text-2xl text-ink-950">{text.welcomeTitle}</h2>
      <ol className="mt-5 flex flex-col gap-4">
        {text.welcomeSteps.map((step, index) => (
          <li key={step} className="flex gap-3 text-sm text-ink-600">
            <span className="flex size-7 shrink-0 items-center justify-center rounded-full bg-tint font-semibold text-brand-600">
              {index + 1}
            </span>
            <span className="pt-1">{step}</span>
          </li>
        ))}
      </ol>
      <Button size="md" className="mt-6" onClick={onUpload}>
        {messages.documents.upload}
        <ArrowRight aria-hidden="true" className="size-4" />
      </Button>
    </Card>
  );
}
