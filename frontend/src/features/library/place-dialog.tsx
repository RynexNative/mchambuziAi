import { useState } from "react";
import { Link } from "react-router";
import { LoadingState } from "../../components/feedback/states";
import { SelectField } from "../../components/form/fields";
import { Button } from "../../components/ui/button";
import { buttonClasses } from "../../components/ui/button-styles";
import { Dialog } from "../../components/ui/dialog";
import { useMessages } from "../../i18n/use-language";
import { routes } from "../../lib/routes";
import type { LibraryCategory } from "../../types/library";

/**
 * Choose the category a document goes into: when adding it to the library, or moving it.
 * With no categories yet, it explains that one must be created first and links to the library.
 */
export function PlaceDialog({
  title,
  description,
  confirmLabel,
  categories,
  current,
  onConfirm,
  onClose,
}: {
  title: string;
  description?: string;
  confirmLabel: string;
  categories: LibraryCategory[] | undefined;
  current?: string | null;
  onConfirm: (category: LibraryCategory) => Promise<void>;
  onClose: () => void;
}) {
  const text = useMessages().app;
  const [chosen, setChosen] = useState(current ?? "");
  const [busy, setBusy] = useState(false);

  if (categories && categories.length === 0) {
    return (
      <Dialog
        title={text.library.needCategoryTitle}
        description={text.library.needCategory}
        onClose={onClose}
        footer={
          <>
            <Button variant="outline" onClick={onClose}>
              {text.actions.cancel}
            </Button>
            <Link to={routes.repository} className={buttonClasses("primary")}>
              {text.library.goToLibrary}
            </Link>
          </>
        }
      />
    );
  }

  const category = categories?.find((c) => c.id === chosen);
  const confirm = async () => {
    if (!category) return;
    setBusy(true);
    try {
      await onConfirm(category);
    } finally {
      setBusy(false);
    }
  };

  return (
    <Dialog
      title={title}
      description={description}
      onClose={onClose}
      footer={
        <>
          <Button variant="outline" onClick={onClose}>
            {text.actions.cancel}
          </Button>
          <Button
            busy={busy}
            disabled={!category || category.id === current}
            onClick={() => void confirm()}
          >
            {confirmLabel}
          </Button>
        </>
      }
    >
      {!categories ? (
        <LoadingState />
      ) : (
        <SelectField
          label={text.library.chooseCategory}
          hint={text.library.chooseCategoryHint}
          value={chosen}
          onChange={(event) => setChosen(event.target.value)}
          required
        >
          <option value="" disabled>
            —
          </option>
          {categories.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name}
            </option>
          ))}
        </SelectField>
      )}
    </Dialog>
  );
}
