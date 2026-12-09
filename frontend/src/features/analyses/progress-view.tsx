import { Check, Circle, LoaderCircle, Play } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router";
import { documentsApi } from "../../api/endpoints";
import { errorText } from "../../api/error-text";
import { Alert } from "../../components/feedback/states";
import { useToast } from "../../components/feedback/toast-context";
import { Button } from "../../components/ui/button";
import { Card } from "../../components/ui/card";
import { useMessages } from "../../i18n/use-language";
import { cn } from "../../lib/cn";
import { routes } from "../../lib/routes";
import type { Analysis } from "../../types/contracts";
import { isStage, STAGES, stageLabel } from "./analysis-stages";

/** Library category ids an analysis was narrowed to; undefined for the whole library. */
function scopedCategoryIds(snapshot: Analysis["config_snapshot"]): string[] | undefined {
  const value: unknown = snapshot.library_categories;
  if (!Array.isArray(value) || value.length === 0) return undefined;
  return value.map((c: { id?: unknown }) => String(c.id));
}

/** Stepper for a queued or running analysis, or the failure message with Try again. */
export function ProgressView({ analysis }: { analysis: Analysis }) {
  const messages = useMessages().app;
  const text = messages.progress;
  const toast = useToast();
  const navigate = useNavigate();
  const [retrying, setRetrying] = useState(false);
  const current = isStage(analysis.stage) ? STAGES.indexOf(analysis.stage) : -1;

  if (analysis.status === "failed") {
    const retry = async () => {
      setRetrying(true);
      try {
        // Try again with the same comparison scope as the failed analysis.
        const next = await documentsApi.startAnalysis(
          analysis.document_id,
          scopedCategoryIds(analysis.config_snapshot),
        );
        navigate(routes.analysis(next.id));
      } catch (caught) {
        toast(errorText(caught, messages.states), "error");
      } finally {
        setRetrying(false);
      }
    };
    return (
      <Alert
        tone="error"
        title={text.failedTitle}
        action={
          <Button variant="outline" size="xs" busy={retrying} onClick={retry}>
            <Play aria-hidden="true" className="size-3.5" />
            {messages.actions.retry}
          </Button>
        }
      >
        {analysis.error || text.failedGeneric}
      </Alert>
    );
  }

  return (
    <Card className="max-w-2xl p-6">
      <div className="flex items-center justify-between gap-4">
        <p className="text-sm font-semibold text-ink-950" aria-live="polite">
          {stageLabel(analysis, text.stages)}
        </p>
        <span className="text-sm text-ink-400 tabular-nums">{analysis.progress}%</span>
      </div>
      <div
        role="progressbar"
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={analysis.progress}
        className="mt-3 h-2 overflow-hidden rounded-full bg-tint"
      >
        <div
          className="h-full rounded-full bg-linear-to-r from-brand-600 to-sky-500 transition-[width] duration-700"
          style={{ width: `${Math.max(3, analysis.progress)}%` }}
        />
      </div>
      <ol className="mt-6 flex flex-col gap-3">
        {STAGES.map((stage, index) => {
          const done = current > index;
          const active = current === index;
          return (
            <li
              key={stage}
              className={cn(
                "flex items-center gap-3 text-sm",
                done ? "text-ink-800" : active ? "font-semibold text-ink-950" : "text-ink-400",
              )}
            >
              {done ? (
                <Check aria-hidden="true" className="size-4 text-success-700" />
              ) : active ? (
                <LoaderCircle aria-hidden="true" className="size-4 animate-spin text-brand-600" />
              ) : (
                <Circle aria-hidden="true" className="size-4" />
              )}
              {text.stages[stage]}
            </li>
          );
        })}
      </ol>
      <p className="mt-6 text-sm text-ink-400">{text.leave}</p>
    </Card>
  );
}
