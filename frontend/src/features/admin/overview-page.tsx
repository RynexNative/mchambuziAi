import { FileText, Library, ScanSearch, Users, type LucideIcon } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router";
import { activityApi } from "../../api/endpoints";
import { ErrorState, LoadingState } from "../../components/feedback/states";
import { FilterSelect } from "../../components/form/fields";
import { Card, CardHeader } from "../../components/ui/card";
import { PageHeader } from "../../components/ui/page-header";
import { Table, Td, Th } from "../../components/ui/table";
import { useResource } from "../../hooks/use-resource";
import { useLanguage } from "../../i18n/use-language";
import { fill, formatMonth, formatNumber, formatRelative } from "../../lib/format";
import { routes, withQuery } from "../../lib/routes";
import type { MonthUsage } from "../../types/accounts";
import { displayName } from "./use-people";

const MONTH_CHOICES = [3, 6, 12] as const;

function Tile({
  icon: Icon,
  label,
  value,
  note,
}: {
  icon: LucideIcon;
  label: string;
  value: string;
  note?: string;
}) {
  return (
    <Card className="flex items-start gap-4 p-5">
      <span className="flex size-10 items-center justify-center rounded-xl bg-tint text-brand-600">
        <Icon aria-hidden="true" className="size-5" />
      </span>
      <div>
        <p className="text-sm text-ink-400">{label}</p>
        <p className="font-display text-4xl leading-tight text-ink-950">{value}</p>
        {note && <p className="text-xs text-ink-400">{note}</p>}
      </div>
    </Card>
  );
}

/** Two bars per month (documents and analyses), with the numbers written out. */
function MonthChart({ months }: { months: MonthUsage[] }) {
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
      <ol className="flex h-48 items-end gap-3">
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
  );
}

/** Usage statistics of the admin's institution. */
export function OverviewPage() {
  const { messages, language } = useLanguage();
  const text = messages.app.overview;
  const [months, setMonths] = useState<number>(6);
  const stats = useResource(`stats:${months}`, (signal) => activityApi.stats(months, { signal }));

  if (stats.error) return <ErrorState error={stats.error} onRetry={stats.reload} />;
  if (!stats.data) return <LoadingState />;
  const { totals, users } = stats.data;
  const n = (value: number) => formatNumber(value, language);

  return (
    <>
      <PageHeader title={text.title} lead={text.lead} />
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Tile
          icon={Users}
          label={text.totals.users}
          value={n(totals.users)}
          note={fill(text.totals.activeUsers, { count: n(totals.active_users) })}
        />
        <Tile icon={FileText} label={text.totals.documents} value={n(totals.documents)} />
        <Tile icon={ScanSearch} label={text.totals.analyses} value={n(totals.analyses)} />
        <Tile
          icon={Library}
          label={text.totals.repository}
          value={n(totals.repository_documents)}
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

      <Card className="mt-6">
        <CardHeader title={text.people} />
        <Table>
          <thead>
            <tr>
              <Th>{text.columns.person}</Th>
              <Th className="text-right">{text.columns.documents}</Th>
              <Th className="text-right">{text.columns.analyses}</Th>
              <Th className="hidden md:table-cell">{text.columns.lastLogin}</Th>
            </tr>
          </thead>
          <tbody>
            {users.map((user) => (
              <tr key={user.user_id} className="hover:bg-canvas/60">
                <Td>
                  <Link
                    to={withQuery(routes.documents, { uploaded_by: user.user_id })}
                    className="font-medium text-ink-950 hover:text-brand-600 hover:underline"
                  >
                    {displayName(user)}
                  </Link>
                  <p className="text-xs text-ink-400">
                    {messages.app.roles[user.role]}
                    {!user.is_active && ` · ${messages.app.users.inactive}`}
                  </p>
                </Td>
                <Td className="text-right tabular-nums">{n(user.documents)}</Td>
                <Td className="text-right tabular-nums">{n(user.analyses)}</Td>
                <Td className="hidden text-ink-600 md:table-cell">
                  {user.last_login_at
                    ? formatRelative(user.last_login_at, language)
                    : messages.app.users.never}
                </Td>
              </tr>
            ))}
          </tbody>
        </Table>
      </Card>
    </>
  );
}
