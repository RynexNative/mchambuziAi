import { Eye, EyeOff, Filter } from "lucide-react";
import { useState } from "react";
import { errorText } from "../../../api/error-text";
import { useToast } from "../../../components/feedback/toast-context";
import { Button } from "../../../components/ui/button";
import { ConfirmDialog } from "../../../components/ui/dialog";
import { useLanguage } from "../../../i18n/use-language";
import { cn } from "../../../lib/cn";
import { fill, formatNumber, formatPercent } from "../../../lib/format";
import type { SourceKey, SourceRow } from "./report-model";

/** Ranked sources with their share. Select one to see only its passages; exclude or include it. */
export function SourceList({
  sources,
  focused,
  onFocus,
  onSetExcluded,
}: {
  sources: SourceRow[];
  focused: SourceKey | null;
  onFocus: (key: SourceKey | null) => void;
  onSetExcluded: (source: SourceRow, excluded: boolean) => Promise<void>;
}) {
  const { messages, language } = useLanguage();
  const text = messages.app.report;
  const toast = useToast();
  const [confirming, setConfirming] = useState<SourceRow | null>(null);
  const [busyKey, setBusyKey] = useState<SourceKey | null>(null);

  const apply = async (source: SourceRow, excluded: boolean) => {
    setBusyKey(source.key);
    try {
      await onSetExcluded(source, excluded);
      toast(excluded ? text.sourceExcluded : text.sourceIncluded);
      setConfirming(null);
    } catch (caught) {
      toast(errorText(caught, messages.app.states), "error");
    } finally {
      setBusyKey(null);
    }
  };

  if (sources.length === 0) {
    return <p className="px-5 py-6 text-sm text-ink-600">{text.noSources}</p>;
  }

  return (
    <>
      <ol className="divide-y divide-line">
        {sources.map((source) => (
          <li
            key={source.key}
            className={cn("flex items-start gap-3 px-5 py-3", focused === source.key && "bg-tint")}
          >
            <span className="mt-0.5 flex size-6 shrink-0 items-center justify-center rounded-full bg-inverse text-xs font-bold text-on-inverse">
              {source.number}
            </span>
            <div className="min-w-0 flex-1">
              <p
                className={cn(
                  "text-sm font-medium text-ink-950",
                  source.excluded && "line-through opacity-60",
                )}
              >
                {source.title || source.source_ref}
              </p>
              <p className="text-xs text-ink-400">
                {messages.app.sourceTypes[source.source_type]}
                {!source.excluded &&
                  ` · ${fill(messages.app.report.sourceWords, { count: formatNumber(source.matchedWords, language) })}`}
              </p>
              <div className="mt-1.5 flex flex-wrap gap-1">
                <Button
                  variant="ghost"
                  size="xs"
                  aria-pressed={focused === source.key}
                  onClick={() => onFocus(focused === source.key ? null : source.key)}
                >
                  <Filter aria-hidden="true" className="size-3.5" />
                  {focused === source.key ? text.allSources : text.onlySource}
                </Button>
                <Button
                  variant="ghost"
                  size="xs"
                  busy={busyKey === source.key}
                  onClick={() => (source.excluded ? apply(source, false) : setConfirming(source))}
                >
                  {source.excluded ? (
                    <Eye aria-hidden="true" className="size-3.5" />
                  ) : (
                    <EyeOff aria-hidden="true" className="size-3.5" />
                  )}
                  {source.excluded ? text.includeSource : text.excludeSource}
                </Button>
              </div>
            </div>
            {!source.excluded && (
              <span className="text-sm font-semibold text-ink-950 tabular-nums">
                {formatPercent(source.percent, language)}%
              </span>
            )}
          </li>
        ))}
      </ol>
      {confirming && (
        <ConfirmDialog
          title={text.excludeSourceTitle}
          description={text.excludeSourceText}
          confirmLabel={text.excludeSource}
          busy={busyKey === confirming.key}
          onConfirm={() => apply(confirming, true)}
          onClose={() => setConfirming(null)}
        />
      )}
    </>
  );
}
