import { Building2, Pencil, Plus, Power, Users } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router";
import { institutionsApi } from "../../api/endpoints";
import { EmptyState, ErrorState, LoadingState } from "../../components/feedback/states";
import { useToast } from "../../components/feedback/toast-context";
import { Badge } from "../../components/ui/badge";
import { Button } from "../../components/ui/button";
import { Card } from "../../components/ui/card";
import { ConfirmDialog } from "../../components/ui/dialog";
import { PageHeader } from "../../components/ui/page-header";
import { Table, Td, Th } from "../../components/ui/table";
import { useLanguage } from "../../i18n/use-language";
import { fill, formatNumber, formatRelative } from "../../lib/format";
import { routes, withQuery } from "../../lib/routes";
import type { InstitutionSummary } from "../../types/accounts";
import { accountErrorText } from "../admin/people/account-errors";
import { CreateInstitutionDialog } from "./create-institution-dialog";
import { RenameInstitutionDialog } from "./rename-institution-dialog";
import { useInstitutions } from "./use-institutions";

type Open =
  { kind: "create" } | { kind: "rename" | "suspend"; institution: InstitutionSummary } | null;

/** Every institution with its counts. Platform admins see numbers, never documents. */
export function InstitutionsPage() {
  const { messages, language } = useLanguage();
  const text = messages.app;
  const toast = useToast();
  const institutions = useInstitutions(true);
  const [open, setOpen] = useState<Open>(null);
  const [busy, setBusy] = useState(false);
  const n = (value: number) => formatNumber(value, language);

  const replace = (updated: InstitutionSummary) =>
    institutions.setData(institutions.institutions.map((i) => (i.id === updated.id ? updated : i)));

  const setActive = async (institution: InstitutionSummary, active: boolean) => {
    setBusy(true);
    try {
      replace(await institutionsApi.update(institution.id, { is_active: active }));
      toast(active ? text.institutions.restoredDone : text.institutions.suspendedDone);
      setOpen(null);
    } catch (caught) {
      toast(accountErrorText(caught, text), "error");
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <PageHeader
        title={text.institutions.title}
        lead={text.institutions.lead}
        actions={
          <Button size="md" onClick={() => setOpen({ kind: "create" })}>
            <Plus aria-hidden="true" className="size-4" />
            {text.institutions.add}
          </Button>
        }
      />
      <Card>
        {institutions.error ? (
          <div className="p-5">
            <ErrorState error={institutions.error} onRetry={institutions.reload} />
          </div>
        ) : !institutions.data ? (
          <LoadingState />
        ) : institutions.institutions.length === 0 ? (
          <EmptyState icon={Building2}>{text.institutions.empty}</EmptyState>
        ) : (
          <Table>
            <thead>
              <tr>
                <Th>{text.institutions.columns.name}</Th>
                <Th className="text-right">{text.institutions.columns.users}</Th>
                <Th className="text-right">{text.institutions.columns.documents}</Th>
                <Th className="text-right">{text.institutions.columns.analyses}</Th>
                <Th className="hidden md:table-cell">{text.institutions.columns.lastActivity}</Th>
                <Th>{text.institutions.columns.status}</Th>
                <Th>
                  <span className="sr-only">{text.users.edit}</span>
                </Th>
              </tr>
            </thead>
            <tbody>
              {institutions.institutions.map((institution) => (
                <tr key={institution.id} className="transition-colors hover:bg-tint/50">
                  <Td className="font-medium text-ink-950">{institution.name}</Td>
                  <Td className="text-right tabular-nums">{n(institution.users)}</Td>
                  <Td className="text-right tabular-nums">{n(institution.documents)}</Td>
                  <Td className="text-right tabular-nums">{n(institution.analyses)}</Td>
                  <Td className="hidden whitespace-nowrap text-ink-600 md:table-cell">
                    {institution.last_activity_at
                      ? formatRelative(institution.last_activity_at, language)
                      : "—"}
                  </Td>
                  <Td>
                    <Badge tone={institution.is_active ? "success" : "danger"}>
                      {institution.is_active
                        ? text.institutions.active
                        : text.institutions.suspended}
                    </Badge>
                  </Td>
                  <Td>
                    <div className="flex justify-end gap-1">
                      <Link
                        to={withQuery(routes.users, { institution_id: institution.id })}
                        className="inline-flex h-8 items-center gap-1 rounded-full px-2.5 text-xs font-semibold text-ink-600 hover:bg-tint"
                      >
                        <Users aria-hidden="true" className="size-3.5" />
                        {text.institutions.people}
                      </Link>
                      <Button
                        variant="ghost"
                        size="xs"
                        title={text.institutions.rename}
                        onClick={() => setOpen({ kind: "rename", institution })}
                      >
                        <Pencil aria-hidden="true" className="size-3.5" />
                        <span className="sr-only">{text.institutions.rename}</span>
                      </Button>
                      <Button
                        variant="ghost"
                        size="xs"
                        busy={busy && open === null}
                        onClick={() =>
                          institution.is_active
                            ? setOpen({ kind: "suspend", institution })
                            : setActive(institution, true)
                        }
                      >
                        <Power aria-hidden="true" className="size-3.5" />
                        {institution.is_active
                          ? text.institutions.suspend
                          : text.institutions.restore}
                      </Button>
                    </div>
                  </Td>
                </tr>
              ))}
            </tbody>
          </Table>
        )}
      </Card>

      {open?.kind === "create" && (
        <CreateInstitutionDialog
          onCreated={() => institutions.reload()}
          onClose={() => setOpen(null)}
        />
      )}
      {open?.kind === "rename" && (
        <RenameInstitutionDialog
          institution={open.institution}
          onSaved={(updated) => {
            replace(updated);
            toast(text.institutions.renamed);
            setOpen(null);
          }}
          onClose={() => setOpen(null)}
        />
      )}
      {open?.kind === "suspend" && (
        <ConfirmDialog
          title={fill(text.institutions.suspendTitle, { name: open.institution.name })}
          description={text.institutions.suspendText}
          confirmLabel={text.institutions.suspend}
          danger
          busy={busy}
          onConfirm={() => setActive(open.institution, false)}
          onClose={() => setOpen(null)}
        />
      )}
    </>
  );
}
