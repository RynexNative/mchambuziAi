import { useState, type FormEvent } from "react";
import { repositoryApi } from "../../api/endpoints";
import { Alert } from "../../components/feedback/states";
import { TextField } from "../../components/form/fields";
import { Button } from "../../components/ui/button";
import { Dialog } from "../../components/ui/dialog";
import { useMessages } from "../../i18n/use-language";
import type { LibraryCategory } from "../../types/library";
import { libraryErrorText } from "./library-errors";

export const MAX_CATEGORY_NAME = 120;
export const MAX_CATEGORY_DESCRIPTION = 300;

/** Name and description of a category: a new one, or `category` when editing. */
export function CategoryForm({
  category,
  formId,
  onSaved,
  onBusy,
}: {
  category?: LibraryCategory;
  formId: string;
  onSaved: (category: LibraryCategory) => void;
  onBusy?: (busy: boolean) => void;
}) {
  const text = useMessages().app;
  const [name, setName] = useState(category?.name ?? "");
  const [description, setDescription] = useState(category?.description ?? "");
  const [error, setError] = useState<string | null>(null);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    if (!name.trim()) return;
    onBusy?.(true);
    setError(null);
    const body = { name: name.trim(), description: description.trim() || null };
    try {
      onSaved(
        category
          ? await repositoryApi.updateCategory(category.id, body)
          : await repositoryApi.createCategory(body),
      );
    } catch (caught) {
      setError(libraryErrorText(caught, text));
    } finally {
      onBusy?.(false);
    }
  };

  return (
    <form id={formId} onSubmit={submit} className="flex flex-col gap-4">
      <TextField
        label={text.library.name}
        hint={text.library.nameHint}
        maxLength={MAX_CATEGORY_NAME}
        value={name}
        onChange={(event) => setName(event.target.value)}
        required
        autoFocus
      />
      <TextField
        label={text.library.description}
        maxLength={MAX_CATEGORY_DESCRIPTION}
        value={description}
        onChange={(event) => setDescription(event.target.value)}
      />
      {error && <Alert tone="error">{error}</Alert>}
    </form>
  );
}

/** Create a category, or edit `category`. */
export function CategoryDialog({
  category,
  onSaved,
  onClose,
}: {
  category?: LibraryCategory;
  onSaved: (category: LibraryCategory) => void;
  onClose: () => void;
}) {
  const text = useMessages().app;
  const [busy, setBusy] = useState(false);
  return (
    <Dialog
      title={category ? text.library.editCategory : text.library.newCategory}
      onClose={onClose}
      footer={
        <>
          <Button variant="outline" onClick={onClose}>
            {text.actions.cancel}
          </Button>
          <Button type="submit" form="category-form" busy={busy}>
            {text.actions.save}
          </Button>
        </>
      }
    >
      <CategoryForm category={category} formId="category-form" onSaved={onSaved} onBusy={setBusy} />
    </Dialog>
  );
}
