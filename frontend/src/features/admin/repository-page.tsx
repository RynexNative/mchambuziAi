import { FolderPlus, Library, Pencil, Trash2, Upload } from "lucide-react";
import { useState } from "react";
import { useSearchParams } from "react-router";
import { repositoryApi } from "../../api/endpoints";
import { Alert, EmptyState, ErrorState, LoadingState } from "../../components/feedback/states";
import { useToast } from "../../components/feedback/toast-context";
import { Button } from "../../components/ui/button";
import { Card, CardHeader } from "../../components/ui/card";
import { ConfirmDialog, Dialog } from "../../components/ui/dialog";
import { PageHeader } from "../../components/ui/page-header";
import { Pager } from "../../components/ui/pager";
import { useResource } from "../../hooks/use-resource";
import { useLanguage } from "../../i18n/use-language";
import { cn } from "../../lib/cn";
import { fill, formatNumber } from "../../lib/format";
import type { LibraryCategory } from "../../types/library";
import { anyProcessing, PROCESSING_POLL_MS } from "../documents/document-format";
import { DocumentTable } from "../documents/document-table";
import { UploadDialog } from "../documents/upload-dialog";
import { CategoryDialog, CategoryForm } from "../library/category-dialog";
import { libraryErrorText } from "../library/library-errors";

const PAGE_SIZE = 25;

/** No categories yet: the library cannot take theses until the admin creates one. */
function FirstCategory({ onCreated }: { onCreated: (category: LibraryCategory) => void }) {
  const text = useLanguage().messages.app.library;
  const [busy, setBusy] = useState(false);
  return (
    <Card className="mx-auto max-w-2xl p-6 sm:p-8">
      <span className="flex size-12 items-center justify-center rounded-2xl bg-tint text-brand-600">
        <FolderPlus aria-hidden="true" className="size-6" />
      </span>
      <h2 className="mt-4 font-display text-2xl text-ink-950">{text.setupTitle}</h2>
      <p className="mt-2 text-sm leading-relaxed text-ink-600">{text.setupBody}</p>
      <p className="mt-2 text-xs text-ink-400">{text.setupExamples}</p>
      <div className="mt-6">
        <CategoryForm formId="first-category" onSaved={onCreated} onBusy={setBusy} />
      </div>
      <Button type="submit" form="first-category" size="md" busy={busy} className="mt-4">
        <FolderPlus aria-hidden="true" className="size-4" />
        {text.createFirst}
      </Button>
    </Card>
  );
}

/** The shelves: every category with its number of theses, plus "All categories". */
function CategoryList({
  categories,
  selected,
  onSelect,
}: {
  categories: LibraryCategory[];
  selected: string | null;
  onSelect: (id: string | null) => void;
}) {
  const { messages, language } = useLanguage();
  const text = messages.app.library;
  const total = categories.reduce((sum, c) => sum + c.document_count, 0);
  const item = (id: string | null, name: string, count: number) => (
    <li key={id ?? "all"}>
      <button
        type="button"
        onClick={() => onSelect(id)}
        aria-current={selected === id ? "true" : undefined}
        className={cn(
          "flex w-full items-center justify-between gap-3 rounded-xl px-3 py-2 text-left text-sm",
          "focus-visible:outline-2 focus-visible:outline-brand-500",
          selected === id
            ? "bg-inverse font-medium text-on-inverse"
            : "text-ink-800 hover:bg-tint hover:text-ink-950",
        )}
      >
        <span className="min-w-0 truncate">{name}</span>
        <span
          className={cn(
            "shrink-0 text-xs tabular-nums",
            selected === id ? "text-on-inverse/70" : "text-ink-400",
          )}
        >
          {formatNumber(count, language)}
        </span>
      </button>
    </li>
  );
  return (
    <Card className="p-2">
      <p className="px-3 pt-2 pb-1 text-xs font-semibold tracking-wide text-ink-400 uppercase">
        {text.categories}
      </p>
      <ul className="flex flex-col gap-0.5">
        {item(null, text.allCategories, total)}
        {categories.map((c) => item(c.id, c.name, c.document_count))}
      </ul>
    </Card>
  );
}

/** Past theses used as comparison sources for the institution, filed in categories (admins). */
export function RepositoryPage() {
  const { messages, language } = useLanguage();
  const text = messages.app.repository;
  const library = messages.app.library;
  const toast = useToast();
  const [params, setParams] = useSearchParams();
  const [offset, setOffset] = useState(0);
  const [dialog, setDialog] = useState<"upload" | "create" | "edit" | "delete" | null>(null);
  const [deleting, setDeleting] = useState(false);

  const categories = useResource("library-categories", (signal) =>
    repositoryApi.categories({ signal }),
  );
  const selectedId = params.get("category");
  const selected = categories.data?.find((c) => c.id === selectedId) ?? null;
  const filter = selected?.id;
  const documents = useResource(
    categories.data?.length ? `repository:${offset}:${filter ?? ""}` : null,
    (signal) => repositoryApi.list({ offset, limit: PAGE_SIZE, category_id: filter }, { signal }),
    { pollEvery: (list) => (anyProcessing(list) ? PROCESSING_POLL_MS : null) },
  );

  const select = (id: string | null) => {
    setOffset(0);
    setParams(id ? { category: id } : {});
  };
  const refresh = () => {
    categories.reload();
    documents.reload();
  };
  const nameOf = (id: string | null) => categories.data?.find((c) => c.id === id)?.name ?? "—";

  const removeCategory = async () => {
    if (!selected) return;
    setDeleting(true);
    try {
      await repositoryApi.deleteCategory(selected.id);
      toast(library.deleted);
      setDialog(null);
      select(null);
      categories.reload();
    } catch (caught) {
      toast(libraryErrorText(caught, messages.app), "error");
    } finally {
      setDeleting(false);
    }
  };

  if (categories.error) {
    return (
      <>
        <PageHeader title={text.title} lead={text.lead} />
        <ErrorState error={categories.error} onRetry={categories.reload} />
      </>
    );
  }
  if (!categories.data) return <LoadingState />;

  if (categories.data.length === 0) {
    return (
      <>
        <PageHeader title={text.title} lead={text.lead} />
        <FirstCategory
          onCreated={(category) => {
            toast(library.created);
            categories.setData([category]);
            select(category.id);
          }}
        />
      </>
    );
  }

  const count = (n: number) =>
    n === 1 ? library.thesesOne : fill(library.theses, { count: formatNumber(n, language) });

  return (
    <>
      <PageHeader
        title={text.title}
        lead={text.lead}
        actions={
          <>
            <Button variant="outline" size="md" onClick={() => setDialog("create")}>
              <FolderPlus aria-hidden="true" className="size-4" />
              {library.newCategory}
            </Button>
            <Button size="md" onClick={() => setDialog("upload")}>
              <Upload aria-hidden="true" className="size-4" />
              {text.upload}
            </Button>
          </>
        }
      />
      <Alert tone="info" className="mb-4">
        {text.indexing}
      </Alert>

      <div className="grid grid-cols-1 items-start gap-6 lg:grid-cols-[16rem_minmax(0,1fr)]">
        <CategoryList
          categories={categories.data}
          selected={selected?.id ?? null}
          onSelect={select}
        />

        <Card className="min-w-0">
          <CardHeader
            title={selected ? selected.name : library.allCategories}
            description={
              selected
                ? [selected.description, count(selected.document_count)].filter(Boolean).join(" · ")
                : undefined
            }
            actions={
              selected && (
                <>
                  <Button variant="ghost" size="xs" onClick={() => setDialog("edit")}>
                    <Pencil aria-hidden="true" className="size-3.5" />
                    {library.edit}
                  </Button>
                  <Button variant="ghost" size="xs" onClick={() => setDialog("delete")}>
                    <Trash2 aria-hidden="true" className="size-3.5" />
                    {library.deleteCategory}
                  </Button>
                </>
              )
            }
          />
          {documents.error ? (
            <div className="p-5">
              <ErrorState error={documents.error} onRetry={documents.reload} />
            </div>
          ) : !documents.data ? (
            <LoadingState />
          ) : documents.data.length === 0 && offset === 0 ? (
            <EmptyState icon={Library}>{selected ? library.emptyCategory : text.empty}</EmptyState>
          ) : (
            <>
              <DocumentTable
                documents={documents.data}
                categoryName={selected ? undefined : nameOf}
                inLibrary
              />
              <Pager
                offset={offset}
                limit={PAGE_SIZE}
                count={documents.data.length}
                onChange={setOffset}
              />
            </>
          )}
        </Card>
      </div>

      {dialog === "upload" && (
        <UploadDialog
          forRepository
          categories={categories.data}
          defaultCategory={selected?.id}
          upload={repositoryApi.upload}
          onClose={() => setDialog(null)}
          onUploaded={() => {
            setDialog(null);
            toast(messages.app.document.added);
            setOffset(0);
            refresh();
          }}
        />
      )}
      {dialog === "create" && (
        <CategoryDialog
          onClose={() => setDialog(null)}
          onSaved={(category) => {
            setDialog(null);
            toast(library.created);
            categories.reload();
            select(category.id);
          }}
        />
      )}
      {dialog === "edit" && selected && (
        <CategoryDialog
          category={selected}
          onClose={() => setDialog(null)}
          onSaved={() => {
            setDialog(null);
            toast(library.saved);
            categories.reload();
          }}
        />
      )}
      {dialog === "delete" &&
        selected &&
        (selected.document_count > 0 ? (
          <Dialog
            title={library.deleteCategory}
            description={library.notEmptyHint}
            onClose={() => setDialog(null)}
            footer={<Button onClick={() => setDialog(null)}>{messages.app.actions.close}</Button>}
          />
        ) : (
          <ConfirmDialog
            title={fill(library.deleteConfirmTitle, { name: selected.name })}
            description={library.deleteConfirm}
            confirmLabel={library.deleteCategory}
            danger
            busy={deleting}
            onConfirm={() => void removeCategory()}
            onClose={() => setDialog(null)}
          />
        ))}
    </>
  );
}
