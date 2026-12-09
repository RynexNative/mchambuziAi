import { Download, Info, RotateCcw } from "lucide-react";
import { useState } from "react";
import { analysesApi } from "../../../api/endpoints";
import { errorText } from "../../../api/error-text";
import { Alert } from "../../../components/feedback/states";
import { useToast } from "../../../components/feedback/toast-context";
import { Button } from "../../../components/ui/button";
import { Card } from "../../../components/ui/card";
import { useLanguage } from "../../../i18n/use-language";
import { cn } from "../../../lib/cn";
import { fill, formatNumber, formatPercent } from "../../../lib/format";
import type { Match, MatchType, Report } from "../../../types/contracts";
import { SCORE_TONE, SWATCH, TYPE_FILL, TYPE_TEXT } from "./match-styles";
import { excludedCount } from "./report-model";

const TYPES: MatchType[] = ["exact", "paraphrase", "translation"];

async function downloadPdf(analysisId: string): Promise<void> {
  const { blob, filename } = await analysesApi.reportPdf(analysisId);
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename ?? "report.pdf";
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/** Headline number, how it is made, the split by type, and the PDF download. */
export function ScoreSummary({
  analysisId,
  report,
  matches,
  onIncludeAll,
}: {
  analysisId: string;
  report: Report;
  matches: Match[];
  onIncludeAll: () => Promise<void>;
}) {
  const { messages, language } = useLanguage();
  const text = messages.app.report;
  const toast = useToast();
  const [exporting, setExporting] = useState(false);
  const [resetting, setResetting] = useState(false);
  const excluded = excludedCount(matches);

  const exportPdf = async () => {
    setExporting(true);
    try {
      await downloadPdf(analysisId);
    } catch (caught) {
      toast(errorText(caught, messages.app.states), "error");
    } finally {
      setExporting(false);
    }
  };

  const includeAll = async () => {
    setResetting(true);
    try {
      await onIncludeAll();
    } catch (caught) {
      toast(errorText(caught, messages.app.states), "error");
    } finally {
      setResetting(false);
    }
  };

  return (
    <Card className="p-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="text-sm font-semibold text-ink-400">{text.similarity}</p>
          <p className={cn("font-display text-6xl leading-none", SCORE_TONE)}>
            {formatPercent(report.similarity_percent, language)}
            <span className="text-3xl">%</span>
          </p>
          <p className="mt-3 text-sm text-ink-600">
            {fill(text.wordsMatched, { count: formatNumber(report.matched_words, language) })}
            {" · "}
            {fill(text.wordsCounted, { count: formatNumber(report.total_words, language) })}
          </p>
        </div>
        <Button variant="dark" busy={exporting} onClick={exportPdf}>
          <Download aria-hidden="true" className="size-4" />
          {exporting ? text.exporting : text.exportPdf}
        </Button>
      </div>

      <p className="mt-4 flex gap-2 text-xs leading-relaxed text-ink-400">
        <Info aria-hidden="true" className="mt-0.5 size-3.5 shrink-0" />
        {text.howCalculated}
      </p>

      <div className="mt-5">
        <p className="mb-2 text-xs font-semibold tracking-wide text-ink-400 uppercase">
          {text.byType}
        </p>
        <ul className="flex flex-col gap-2">
          {TYPES.map((type) => {
            const value = report.by_type[type] ?? 0;
            return (
              <li
                key={type}
                className="grid grid-cols-[8rem_1fr_3.5rem] items-center gap-3 text-sm"
              >
                <span className="flex items-center gap-2 text-ink-800">
                  <span
                    aria-hidden="true"
                    className={cn("size-3 rounded-sm ring-1", SWATCH[type])}
                  />
                  {messages.app.matchTypes[type]}
                </span>
                <span className="h-2 overflow-hidden rounded-full bg-tint">
                  <span
                    className={cn("block h-full rounded-full", TYPE_FILL[type])}
                    style={{ width: `${Math.min(100, value)}%` }}
                  />
                </span>
                <span className={cn("text-right font-semibold tabular-nums", TYPE_TEXT[type])}>
                  {formatPercent(value, language)}%
                </span>
              </li>
            );
          })}
        </ul>
      </div>

      {excluded > 0 && (
        <Alert
          tone="warning"
          className="mt-5"
          action={
            <Button variant="outline" size="xs" busy={resetting} onClick={includeAll}>
              <RotateCcw aria-hidden="true" className="size-3.5" />
              {text.resetExclusions}
            </Button>
          }
        >
          {fill(excluded === 1 ? text.adjustedOne : text.adjusted, { count: excluded })}
        </Alert>
      )}

      <p className="mt-5 rounded-xl bg-tint px-4 py-3 text-sm font-medium text-ink-800">
        {report.disclaimer}
      </p>
    </Card>
  );
}
