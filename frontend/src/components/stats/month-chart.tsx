import { useLanguage } from "../../i18n/use-language";
import { formatMonth, formatNumber } from "../../lib/format";
import type { MonthUsage } from "../../types/accounts";

/** Two bars per month (documents and analyses), with the numbers written out. */
export function MonthChart({ months }: { months: MonthUsage[] }) {
  const { messages, language } = useLanguage();
  const text = messages.app.overview;
  const peak = Math.max(1, ...months.flatMap((m) => [m.documents, m.analyses]));
  return (
    <div className="px-5 py-4">
      <ul className="mb-3 flex gap-4 text-xs text-ink-600">
        <li className="flex items-center gap-1.5">
          <span aria-hidden="true" className="size-3 rounded-sm bg-brand-600" />
          {text.monthDocuments}
        </li>
        <li className="flex items-center gap-1.5">
          <span aria-hidden="true" className="size-3 rounded-sm bg-sky-500/60" />
          {text.monthAnalyses}
        </li>
      </ul>
      {/* Narrow screens scroll sideways rather than squeezing the month labels together. */}
      <div className="overflow-x-auto">
        <ol className="flex h-48 min-w-md items-end gap-3">
          {months.map((month) => (
            <li key={month.month} className="flex h-full flex-1 flex-col items-center gap-2">
              <div
                className="flex w-full flex-1 items-end justify-center gap-1"
                aria-label={`${formatMonth(month.month, language)}: ${text.monthDocuments} ${month.documents}, ${text.monthAnalyses} ${month.analyses}`}
              >
                <span
                  className="w-1/3 max-w-6 rounded-t bg-brand-600"
                  style={{ height: `${(month.documents / peak) * 100}%` }}
                  title={`${text.monthDocuments}: ${month.documents}`}
                />
                <span
                  className="w-1/3 max-w-6 rounded-t bg-sky-500/60"
                  style={{ height: `${(month.analyses / peak) * 100}%` }}
                  title={`${text.monthAnalyses}: ${month.analyses}`}
                />
              </div>
              <span className="text-[11px] whitespace-nowrap text-ink-400">
                {formatMonth(month.month, language)}
              </span>
              <span className="text-[11px] text-ink-600 tabular-nums">
                {formatNumber(month.documents, language)} / {formatNumber(month.analyses, language)}
              </span>
            </li>
          ))}
        </ol>
      </div>
    </div>
  );
}
