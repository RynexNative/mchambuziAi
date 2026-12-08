import { Activity, FileText, KeyRound, Pencil, Power, UserPlus, Users } from "lucide-react";
import { useState } from "react";
import { Link, useSearchParams } from "react-router";
import { activityApi, usersApi } from "../../../api/endpoints";
import { EmptyState, ErrorState, LoadingState } from "../../../components/feedback/states";
import { useToast } from "../../../components/feedback/toast-context";
import { FilterSelect } from "../../../components/form/fields";
import { Badge } from "../../../components/ui/badge";
import { Button } from "../../../components/ui/button";
import { Card } from "../../../components/ui/card";
import { ConfirmDialog } from "../../../components/ui/dialog";
import { PageHeader } from "../../../components/ui/page-header";
import { Pager } from "../../../components/ui/pager";
import { Table, Td, Th } from "../../../components/ui/table";
import { useDebounced } from "../../../hooks/use-debounced";
import { useResource } from "../../../hooks/use-resource";
import { useLanguage } from "../../../i18n/use-language";
import { formatNumber, formatRelative } from "../../../lib/format";
import { routes, withQuery } from "../../../lib/routes";
import type { User, UserRole } from "../../../types/accounts";
import { isPlatformAdmin } from "../../auth/roles";
import { useMe } from "../../auth/use-auth";
import { useInstitutions } from "../../platform/use-institutions";
import { displayName } from "../use-people";
import { accountErrorText } from "./account-errors";
import { CreatePersonDialog } from "./create-person-dialog";
import { EditPersonDialog } from "./edit-person-dialog";
import { ResetPasswordDialog } from "./reset-password-dialog";

const PAGE_SIZE = 25;

type Open = { kind: "create" } | { kind: "edit" | "reset" | "toggle"; user: User } | null;

/** Accounts: institution admins see their institution, platform admins see every one. */
export function PeoplePage() {
  const me = useMe();
  const { messages, language } = useLanguage();
  const text = messages.app;
  const toast = useToast();
  const platform = isPlatformAdmin(me);
  const { institutions, byId: institutionById } = useInstitutions(platform);
  const [params, setParams] = useSearchParams();
  const institutionId = params.get("institution_id") ?? "";
  const [search, setSearch] = useState("");
  const [role, setRole] = useState<UserRole | "">("");
  const [state, setState] = useState<"" | "active" | "inactive">("");
  const [offset, setOffset] = useState(0);
  const [open, setOpen] = useState<Open>(null);
  const [toggling, setToggling] = useState(false);
  const query = useDebounced(search.trim());

  const filters = {
    q: query || undefined,
    role: role || undefined,
    is_active: state === "" ? undefined : state === "active",
    institution_id: institutionId || undefined,
    offset,
    limit: PAGE_SIZE,
  };
  const people = useResource(`people:${JSON.stringify(filters)}`, (signal) =>
    usersApi.list(filters, { signal }),
  );

  // Work per person (documents checked, analyses) for institution admins, from GET /stats.
  const stats = useResource(platform ? null : "people-work", (signal) =>
    activityApi.stats(1, { signal }),
  );
  const work = new Map(stats.data?.users.map((u) => [u.user_id, u]));

  const replace = (user: User) => {
    if (people.data) {
      people.setData({
        ...people.data,
        items: people.data.items.map((u) => (u.id === user.id ? user : u)),
      });
    }
  };

  const toggleActive = async (user: User) => {
    setToggling(true);
    try {
      replace(await usersApi.update(user.id, { is_active: !user.is_active }));
      toast(user.is_active ? text.users.deactivated : text.users.reactivated);
      setOpen(null);
    } catch (caught) {
      toast(accountErrorText(caught, text), "error");
    } finally {
      setToggling(false);
    }
  };

  const changeFilter = (apply: () => void) => {
    apply();
    setOffset(0);
  };

  return (
    <>
      <PageHeader
        title={text.users.title}
        lead={platform ? text.users.leadPlatform : text.users.lead}
        actions={
          <Button size="md" onClick={() => setOpen({ kind: "create" })}>
            <UserPlus aria-hidden="true" className="size-4" />
            {text.users.add}
          </Button>
        }
      />
      <Card>
        <div className="flex flex-wrap gap-3 border-b border-line px-5 py-3">
          <label className="min-w-56 flex-1">
            <span className="sr-only">{text.users.search}</span>
            <input
              type="search"
              value={search}
              placeholder={text.users.search}
              onChange={(event) => changeFilter(() => setSearch(event.target.value))}
              maxLength={100}
              className="h-10 w-full rounded-xl bg-surface px-3.5 text-sm ring-1 ring-line placeholder:text-ink-400 focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-500"
            />
          </label>
          {platform && (
            <FilterSelect
              label={text.users.institution}
              value={institutionId}
              onChange={(event) =>
                changeFilter(() =>
                  setParams(event.target.value ? { institution_id: event.target.value } : {}),
                )
              }
            >
              <option value="">{text.users.allInstitutions}</option>
              {institutions.map((institution) => (
                <option key={institution.id} value={institution.id}>
                  {institution.name}
                </option>
              ))}
            </FilterSelect>
          )}
          <FilterSelect
            label={text.users.role}
            value={role}
            onChange={(event) => changeFilter(() => setRole(event.target.value as UserRole | ""))}
          >
            <option value="">{text.users.allRoles}</option>
            <option value="lecturer">{text.roles.lecturer}</option>
            <option value="admin">{text.roles.admin}</option>
          </FilterSelect>
          <FilterSelect
            label={text.users.columns.status}
            value={state}
            onChange={(event) =>
              changeFilter(() => setState(event.target.value as "" | "active" | "inactive"))
            }
          >
            <option value="">{text.users.allStates}</option>
            <option value="active">{text.users.activeOnly}</option>
            <option value="inactive">{text.users.inactiveOnly}</option>
          </FilterSelect>
        </div>

        {people.error ? (
          <div className="p-5">
            <ErrorState error={people.error} onRetry={people.reload} />
          </div>
        ) : !people.data ? (
          <LoadingState />
        ) : people.data.items.length === 0 ? (
          <EmptyState icon={Users}>{text.users.empty}</EmptyState>
        ) : (
          <>
            <Table>
              <thead>
                <tr>
                  <Th>{text.users.columns.name}</Th>
                  <Th>{text.users.columns.role}</Th>
                  {platform && <Th>{text.users.columns.institution}</Th>}
                  {!platform && (
                    <>
                      <Th className="hidden text-right lg:table-cell">
                        {text.overview.columns.documents}
                      </Th>
                      <Th className="hidden text-right lg:table-cell">
                        {text.overview.columns.analyses}
                      </Th>
                    </>
                  )}
                  <Th className="hidden md:table-cell">{text.users.columns.lastLogin}</Th>
                  <Th>{text.users.columns.status}</Th>
                  <Th>
                    <span className="sr-only">{text.users.edit}</span>
                  </Th>
                </tr>
              </thead>
              <tbody>
                {people.data.items.map((user) => (
                  <tr key={user.id} className="transition-colors hover:bg-tint/50">
                    <Td>
                      <p className="font-medium text-ink-950">{displayName(user)}</p>
                      {user.full_name && <p className="text-xs text-ink-400">{user.email}</p>}
                    </Td>
                    <Td className="text-ink-600">{text.roles[user.role]}</Td>
                    {platform && (
                      <Td className="text-ink-600">
                        {user.institution_id
                          ? (institutionById.get(user.institution_id)?.name ?? "—")
                          : "—"}
                      </Td>
                    )}
                    {!platform && (
                      <>
                        <Td className="hidden text-right tabular-nums lg:table-cell">
                          {formatNumber(work.get(user.id)?.documents ?? 0, language)}
                        </Td>
                        <Td className="hidden text-right tabular-nums lg:table-cell">
                          {formatNumber(work.get(user.id)?.analyses ?? 0, language)}
                        </Td>
                      </>
                    )}
                    <Td className="hidden whitespace-nowrap text-ink-600 md:table-cell">
                      {user.last_login_at
                        ? formatRelative(user.last_login_at, language)
                        : text.users.never}
                    </Td>
                    <Td>
                      <Badge tone={user.is_active ? "success" : "muted"}>
                        {user.is_active ? text.users.active : text.users.inactive}
                      </Badge>
                    </Td>
                    <Td>
                      <div className="flex flex-wrap justify-end gap-1">
                        {!platform && (
                          <Link
                            to={withQuery(routes.documents, { uploaded_by: user.id })}
                            title={text.users.viewWork}
                            className="inline-flex h-8 items-center gap-1 rounded-full px-2.5 text-xs font-semibold text-ink-600 hover:bg-tint"
                          >
                            <FileText aria-hidden="true" className="size-3.5" />
                            <span className="hidden xl:inline">{text.users.viewWork}</span>
                          </Link>
                        )}
                        <Link
                          to={withQuery(routes.activity, { user_id: user.id })}
                          title={text.users.viewActivity}
                          className="inline-flex h-8 items-center gap-1 rounded-full px-2.5 text-xs font-semibold text-ink-600 hover:bg-tint"
                        >
                          <Activity aria-hidden="true" className="size-3.5" />
                          <span className="hidden xl:inline">{text.users.viewActivity}</span>
                        </Link>
                        <Button
                          variant="ghost"
                          size="xs"
                          title={text.users.edit}
                          onClick={() => setOpen({ kind: "edit", user })}
                        >
                          <Pencil aria-hidden="true" className="size-3.5" />
                          <span className="sr-only">{text.users.edit}</span>
                        </Button>
                        <Button
                          variant="ghost"
                          size="xs"
                          title={text.users.resetPassword}
                          onClick={() => setOpen({ kind: "reset", user })}
                        >
                          <KeyRound aria-hidden="true" className="size-3.5" />
                          <span className="sr-only">{text.users.resetPassword}</span>
                        </Button>
                        <Button
                          variant="ghost"
                          size="xs"
                          title={user.is_active ? text.users.deactivate : text.users.reactivate}
                          disabled={user.id === me.id}
                          onClick={() =>
                            user.is_active ? setOpen({ kind: "toggle", user }) : toggleActive(user)
                          }
                        >
                          <Power aria-hidden="true" className="size-3.5" />
                          <span className="sr-only">
                            {user.is_active ? text.users.deactivate : text.users.reactivate}
                          </span>
                        </Button>
                      </div>
                    </Td>
                  </tr>
                ))}
              </tbody>
            </Table>
            <Pager
              offset={offset}
              limit={PAGE_SIZE}
              count={people.data.items.length}
              total={people.data.total}
              onChange={setOffset}
            />
          </>
        )}
      </Card>

      {open?.kind === "create" && (
        <CreatePersonDialog
          institutions={platform ? institutions : undefined}
          defaultInstitutionId={institutionId || undefined}
          onCreated={() => people.reload()}
          onClose={() => setOpen(null)}
        />
      )}
      {open?.kind === "edit" && (
        <EditPersonDialog
          user={open.user}
          onSaved={(user) => {
            replace(user);
            toast(text.users.updated);
            setOpen(null);
          }}
          onClose={() => setOpen(null)}
        />
      )}
      {open?.kind === "reset" && (
        <ResetPasswordDialog user={open.user} onClose={() => setOpen(null)} />
      )}
      {open?.kind === "toggle" && (
        <ConfirmDialog
          title={`${text.users.deactivate}: ${displayName(open.user)}`}
          description={text.users.lead}
          confirmLabel={text.users.deactivate}
          danger
          busy={toggling}
          onConfirm={() => toggleActive(open.user)}
          onClose={() => setOpen(null)}
        />
      )}
    </>
  );
}
