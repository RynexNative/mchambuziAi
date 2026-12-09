import { Play } from "lucide-react";
import { useState, type ReactNode } from "react";
import { documentsApi, repositoryApi } from "../../api/endpoints";
import { errorText } from "../../api/error-text";
import { Alert, ErrorState, LoadingState } from "../../components/feedback/states";
import { useToast } from "../../components/feedback/toast-context";
import { Button } from "../../components/ui/button";
import { Dialog } from "../../components/ui/dialog";
import { useResource } from "../../hooks/use-resource";
import { useMessages } from "../../i18n/use-language";
import { cn } from "../../lib/cn";
import { fill } from "../../lib/format";
import type { Analysis } from "../../types/contracts";
import type { LibraryCategory } from "../../types/library";

type Scope = "whole" | "some";

/**
 * Start an analysis, choosing what it is compared with: the whole thesis library (the default)
 * or only some categories. Narrowing explains plainly what will be missed and must be
 * acknowledged before it starts (ADR 0010).
 */
export function StartAnalysisDialog({
  documentId,
  onStarted,
  onClose,
}: {
  documentId: string;
  onStarted: (analysis: Analysis) => void;
  onClose: () => void;
}) {
  const messages = useMessages().app;
  const text = messages.startDialog;
  const toast = useToast();
  const categories = useResource("library-categories", (signal) =>
    repositoryApi.categories({ signal }),
  );
  const [scope, setScope] = useState<Scope>("whole");
  const [chosen, setChosen] = useState<ReadonlySet<string>>(new Set());
  const [understood, setUnderstood] = useState(false);
  const [busy, setBusy] = useState(false);

  const list = categories.data ?? [];
  const total = list.reduce((sum, c) => sum + c.document_count, 0);
  const picked = list.filter((c) => chosen.has(c.id));
  const narrowing = scope === "some";
  const ready = categories.data !== undefined && (!narrowing || (picked.length > 0 && understood));

  const toggle = (id: string) => {
    setChosen((current) => {
      const next = new Set(current);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
    setUnderstood(false); // a new selection needs a new acknowledgement
  };

  const start = async () => {
    setBusy(true);
    try {
      const analysis = await documentsApi.startAnalysis(
        documentId,
        narrowing ? picked.map((c) => c.id) : undefined,
      );
      toast(messages.document.started);
      onStarted(analysis);
    } catch (caught) {
      toast(errorText(caught, messages.states), "error");
      setBusy(false);
    }
  };

  return (
    <Dialog
      wide
      title={text.title}
      description={text.description}
      onClose={onClose}
      footer={
        <>
          <Button variant="outline" onClick={onClose}>
            {messages.actions.cancel}
          </Button>
          <Button busy={busy} disabled={!ready} onClick={() => void start()}>
            <Play aria-hidden="true" className="size-4" />
            {text.start}
          </Button>
        </>
      }
    >
      {categories.error ? (
        <ErrorState error={categories.error} onRetry={categories.reload} />
      ) : !categories.data ? (
        <LoadingState />
      ) : total === 0 ? (
        <Alert>{text.noLibrary}</Alert>
      ) : (
        <fieldset className="flex flex-col gap-3">
          <legend className="sr-only">{text.description}</legend>
          <ScopeOption
            checked={!narrowing}
            onSelect={() => setScope("whole")}
            label={text.whole}
            hint={fill(total === 1 ? text.wholeHintOne : text.wholeHint, { count: total })}
          />
          <ScopeOption
            checked={narrowing}
            onSelect={() => setScope("some")}
            label={text.some}
            hint={text.someHint}
          >
            {narrowing && <CategoryChecklist categories={list} chosen={chosen} onToggle={toggle} />}
          </ScopeOption>

          {narrowing && picked.length === 0 && (
            <p className="text-sm text-ink-400">{text.pickOne}</p>
          )}
          {narrowing && picked.length > 0 && (
            <Alert tone="warning" title={text.warningTitle}>
              <p className="font-medium">
                {fill(text.warningScope, {
                  names: picked.map((c) => c.name).join(", "),
                  count: picked.reduce((sum, c) => sum + c.document_count, 0),
                  total,
                })}
              </p>
              <ul className="mt-2 list-disc space-y-1 pl-5">
                <li>{text.warningMissed}</li>
                <li>{text.warningScore}</li>
                <li>{text.warningReport}</li>
                <li>{text.warningSpeed}</li>
              </ul>
              <label className="mt-3 flex cursor-pointer items-start gap-2 font-medium">
                <input
                  type="checkbox"
                  checked={understood}
                  onChange={(event) => setUnderstood(event.target.checked)}
                  className="mt-0.5 size-4 shrink-0 accent-warning-700"
                />
                {text.acknowledge}
              </label>
            </Alert>
          )}
        </fieldset>
      )}
    </Dialog>
  );
}

function ScopeOption({
  checked,
  onSelect,
  label,
  hint,
  children,
}: {
  checked: boolean;
  onSelect: () => void;
  label: string;
  hint: string;
  children?: ReactNode;
}) {
  return (
    <div
      className={cn(
        "rounded-xl px-4 py-3 ring-1",
        checked ? "bg-tint ring-brand-500" : "ring-line hover:ring-ink-400",
      )}
    >
      <label className="flex cursor-pointer items-start gap-3">
        <input
          type="radio"
          name="analysis-scope"
          checked={checked}
          onChange={onSelect}
          className="mt-1 size-4 shrink-0 accent-brand-600"
        />
        <span>
          <span className="block text-sm font-semibold text-ink-950">{label}</span>
          <span className="block text-sm">{hint}</span>
        </span>
      </label>
      {children}
    </div>
  );
}

function CategoryChecklist({
  categories,
  chosen,
  onToggle,
}: {
  categories: LibraryCategory[];
  chosen: ReadonlySet<string>;
  onToggle: (id: string) => void;
}) {
  const text = useMessages().app.startDialog;
  return (
    <ul className="mt-3 grid max-h-56 gap-1 overflow-y-auto pl-7 sm:grid-cols-2">
      {categories.map((category) => (
        <li key={category.id}>
          <label className="flex cursor-pointer items-center gap-2 rounded-lg px-2 py-1.5 text-sm hover:bg-surface">
            <input
              type="checkbox"
              checked={chosen.has(category.id)}
              onChange={() => onToggle(category.id)}
              className="size-4 shrink-0 accent-brand-600"
            />
            <span className="min-w-0 flex-1 truncate text-ink-950">{category.name}</span>
            <span className="text-xs text-ink-400">
              {category.document_count === 1
                ? text.thesesOne
                : fill(text.theses, { count: category.document_count })}
            </span>
          </label>
        </li>
      ))}
    </ul>
  );
}
