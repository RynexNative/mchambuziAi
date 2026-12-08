import { FileText, Library, ScanSearch, Users } from "lucide-react";
import { useState } from "react";
import { activityApi } from "../../api/endpoints";
import { ErrorState, LoadingState } from "../../components/feedback/states";
import { FilterSelect } from "../../components/form/fields";
import { MonthChart } from "../../components/stats/month-chart";
import { Tile } from "../../components/stats/stat-tile";
import { Card, CardHeader } from "../../components/ui/card";
import { useResource } from "../../hooks/use-resource";
import { useLanguage } from "../../i18n/use-language";
import { fill, formatNumber } from "../../lib/format";

const MONTH_CHOICES = [3, 6, 12] as const;

/** Institution-wide usage for admins: totals and work per month (GET /stats). */
export function InstitutionSection({ name }: { name: string | null }) {
  const { messages, language } = useLanguage();
  const text = messages.app.overview;
  const [months, setMonths] = useState<number>(6);
  const stats = useResource(`stats:${months}`, (signal) => activityApi.stats(months, { signal }));
  const n = (value: number) => formatNumber(value, language);

  return (
    <section aria-labelledby="institution-heading">
      <h2 id="institution-heading" className="mb-4 font-display text-3xl text-ink-950">
        {name ?? text.title}
      </h2>
      {stats.error ? (
        <ErrorState error={stats.error} onRetry={stats.reload} />
      ) : !stats.data ? (
        <LoadingState />
      ) : (
        <>
          <div className="grid grid-cols-2 gap-3 sm:gap-4 xl:grid-cols-4">
            <Tile
              icon={Users}
              label={text.totals.users}
              value={n(stats.data.totals.users)}
              note={fill(text.totals.activeUsers, { count: n(stats.data.totals.active_users) })}
            />
            <Tile
              icon={FileText}
              label={text.totals.documents}
              value={n(stats.data.totals.documents)}
            />
            <Tile
              icon={ScanSearch}
              label={text.totals.analyses}
              value={n(stats.data.totals.analyses)}
            />
            <Tile
              icon={Library}
              label={text.totals.repository}
              value={n(stats.data.totals.repository_documents)}
            />
          </div>
          <Card className="mt-6">
            <CardHeader
              title={fill(text.months, { count: months })}
              actions={
                <FilterSelect
                  label={fill(text.months, { count: months })}
                  value={months}
                  onChange={(event) => setMonths(Number(event.target.value))}
                >
                  {MONTH_CHOICES.map((choice) => (
                    <option key={choice} value={choice}>
                      {fill(text.months, { count: choice })}
                    </option>
                  ))}
                </FilterSelect>
              }
            />
            <MonthChart months={stats.data.months} />
          </Card>
        </>
      )}
    </section>
  );
}
