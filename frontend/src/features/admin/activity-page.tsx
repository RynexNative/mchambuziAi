import { History } from "lucide-react";
import { useState } from "react";
import { useSearchParams } from "react-router";
import { activityApi } from "../../api/endpoints";
import { EmptyState, ErrorState, LoadingState } from "../../components/feedback/states";
import { FilterSelect } from "../../components/form/fields";
import { Card } from "../../components/ui/card";
import { PageHeader } from "../../components/ui/page-header";
import { Pager } from "../../components/ui/pager";
import { Table, Td, Th } from "../../components/ui/table";
import { useResource } from "../../hooks/use-resource";
import type { AppMessages } from "../../i18n/messages/app-en";
import { useLanguage } from "../../i18n/use-language";
import { fill, formatDateTime, formatRelative } from "../../lib/format";
import type { ActivityAction, ActivityEvent } from "../../types/accounts";
import { isPlatformAdmin } from "../auth/roles";
import { useMe } from "../auth/use-auth";
import { displayName, usePeople } from "./use-people";

const PAGE_SIZE = 50;

const ACCOUNT_ACTIONS: ActivityAction[] = [
  "login",
  "login_failed",
  "password_changed",
  "user_created",
  "user_updated",
  "user_password_reset",
  "institution_created",
  "institution_updated",
];
const WORK_ACTIONS: ActivityAction[] = [
  "document_uploaded",
  "analysis_started",
  "match_excluded",
  "match_included",
  "source_excluded",
  "source_included",
  "report_exported",
  "repository_added",
  "repository_removed",
  "repository_moved",
  "category_created",
  "category_updated",
  "category_deleted",
];

/** Short, readable facts from an event's details (titles, emails, what changed). */
function describe(event: ActivityEvent, text: AppMessages): string {
  const d = event.details;
  const parts: string[] = [];
  for (const key of ["title", "name", "email"]) {
    if (typeof d[key] === "string") parts.push(d[key] as string);
  }
  // A source is named by its title; the raw reference (an id, DOI or URL) only when untitled.
  const source = d.source_title ?? d.source_ref;
  if (typeof source === "string") parts.push(source);
  if (typeof d.category === "string")
    parts.push(fill(text.activity.inCategory, { name: d.category }));
  if (typeof d.old_name === "string")
    parts.push(fill(text.activity.renamedFrom, { name: d.old_name }));
  if (typeof d.role === "string" && d.role in text.roles) {
    parts.push(text.roles[d.role as keyof AppMessages["roles"]]);
  }
  if (d.is_active === "True" || d.is_active === true) parts.push(text.users.active);
  if (d.is_active === "False" || d.is_active === false) parts.push(text.users.inactive);
  if (d.full_name === "changed") parts.push(text.users.fullName);
  return parts.join(" · ");
}

/** The audit log. Platform admins see account events only. */
export function ActivityPage() {
  const me = useMe();
  const { messages, language } = useLanguage();
  const text = messages.app;
  const platform = isPlatformAdmin(me);
  const { people, byId } = usePeople(true);
  const [params, setParams] = useSearchParams();
  const userId = params.get("user_id") ?? "";
  const [action, setAction] = useState<ActivityAction | "">("");
  const [offset, setOffset] = useState(0);
  const actions = platform ? ACCOUNT_ACTIONS : [...WORK_ACTIONS, ...ACCOUNT_ACTIONS];

  const filters = {
    user_id: userId || undefined,
    action: action || undefined,
    offset,
    limit: PAGE_SIZE,
  };
  const events = useResource(`activity:${JSON.stringify(filters)}`, (signal) =>
    activityApi.list(filters, { signal }),
  );

  return (
    <>
      <PageHeader
        title={text.activity.title}
        lead={platform ? text.activity.leadPlatform : text.activity.lead}
      />
      <Card>
        <div className="flex flex-wrap gap-3 border-b border-line px-5 py-3">
          <FilterSelect
            label={text.activity.columns.who}
            value={userId}
            onChange={(event) => {
              setOffset(0);
              setParams(event.target.value ? { user_id: event.target.value } : {});
            }}
            className="w-full sm:w-72"
          >
            <option value="">{text.activity.everyone}</option>
            {people.map((person) => (
              <option key={person.id} value={person.id}>
                {displayName(person)}
              </option>
            ))}
          </FilterSelect>
          <FilterSelect
            label={text.activity.columns.what}
            value={action}
            onChange={(event) => {
              setOffset(0);
              setAction(event.target.value as ActivityAction | "");
            }}
          >
            <option value="">{text.activity.allActions}</option>
            {actions.map((value) => (
              <option key={value} value={value}>
                {text.activity.actions[value]}
              </option>
            ))}
          </FilterSelect>
        </div>
        {events.error ? (
          <div className="p-5">
            <ErrorState error={events.error} onRetry={events.reload} />
          </div>
        ) : !events.data ? (
          <LoadingState />
        ) : events.data.items.length === 0 ? (
          <EmptyState icon={History}>{text.activity.empty}</EmptyState>
        ) : (
          <>
            <Table>
              <thead>
                <tr>
                  <Th>{text.activity.columns.when}</Th>
                  <Th>{text.activity.columns.who}</Th>
                  <Th>{text.activity.columns.what}</Th>
                  <Th className="hidden md:table-cell">{text.activity.columns.details}</Th>
                </tr>
              </thead>
              <tbody>
                {events.data.items.map((event) => (
                  <tr key={event.id}>
                    <Td className="whitespace-nowrap text-ink-600">
                      <time
                        dateTime={event.created_at}
                        title={formatDateTime(event.created_at, language)}
                      >
                        {formatRelative(event.created_at, language)}
                      </time>
                    </Td>
                    <Td className="text-ink-800">
                      {event.actor_name ||
                        event.actor_email ||
                        (event.actor_id
                          ? displayName(byId.get(event.actor_id))
                          : text.activity.unknownActor)}
                    </Td>
                    <Td
                      className={
                        event.action === "login_failed"
                          ? "font-medium text-danger-700"
                          : "text-ink-800"
                      }
                    >
                      {text.activity.actions[event.action]}
                    </Td>
                    <Td className="hidden max-w-md truncate text-ink-400 md:table-cell">
                      {describe(event, text)}
                    </Td>
                  </tr>
                ))}
              </tbody>
            </Table>
            <Pager
              offset={offset}
              limit={PAGE_SIZE}
              count={events.data.items.length}
              total={events.data.total}
              onChange={setOffset}
            />
          </>
        )}
      </Card>
    </>
  );
}
