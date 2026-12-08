import { FolderInput, Library, Trash2 } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router";
import { repositoryApi } from "../../api/endpoints";
import { useToast } from "../../components/feedback/toast-context";
import { Button } from "../../components/ui/button";
import { ConfirmDialog } from "../../components/ui/dialog";
import { useMessages } from "../../i18n/use-language";
import { fill } from "../../lib/format";
import { routes } from "../../lib/routes";
import type { Document } from "../../types/contracts";
import type { LibraryCategory } from "../../types/library";
import { libraryErrorText } from "../library/library-errors";
import { PlaceDialog } from "../library/place-dialog";

/**
 * Admin actions on a document: add it to the thesis library (into a category), move it to
 * another category, or take it out. A thesis that was uploaded straight into the library has
 * no other use, so taking it out deletes it.
 */
export function RepositoryToggle({
  document,
  categories,
  onChanged,
}: {
  document: Document;
  categories: LibraryCategory[] | undefined;
  onChanged: (document: Document) => void;
}) {
  const messages = useMessages().app;
  const text = messages.document;
  const toast = useToast();
  const navigate = useNavigate();
  const [dialog, setDialog] = useState<"add" | "move" | "remove" | null>(null);
  const [busy, setBusy] = useState(false);
  const inLibrary = document.in_repository;
  const deleting = inLibrary && document.purpose === "library";

  const fail = (caught: unknown) => toast(libraryErrorText(caught, messages), "error");

  const add = async (category: LibraryCategory) => {
    try {
      onChanged(await repositoryApi.add(document.id, category.id));
      toast(text.added);
      setDialog(null);
    } catch (caught) {
      fail(caught);
    }
  };

  const move = async (category: LibraryCategory) => {
    try {
      onChanged(await repositoryApi.move(document.id, category.id));
      toast(fill(messages.library.moved, { name: category.name }));
      setDialog(null);
    } catch (caught) {
      fail(caught);
    }
  };

  const remove = async () => {
    setBusy(true);
    try {
      await repositoryApi.remove(document.id);
      if (deleting) {
        toast(text.deleted);
        navigate(routes.repository, { replace: true });
        return;
      }
      onChanged({ ...document, in_repository: false, category_id: null });
      toast(text.removed);
      setDialog(null);
    } catch (caught) {
      fail(caught);
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      {inLibrary && (
        <Button variant="outline" onClick={() => setDialog("move")}>
          <FolderInput aria-hidden="true" className="size-4" />
          {messages.library.move}
        </Button>
      )}
      <Button
        variant="outline"
        onClick={() => setDialog(inLibrary ? "remove" : "add")}
        disabled={document.status === "failed"}
      >
        {deleting ? (
          <Trash2 aria-hidden="true" className="size-4" />
        ) : (
          <Library aria-hidden="true" className="size-4" />
        )}
        {!inLibrary
          ? text.addToRepository
          : deleting
            ? text.deleteFromLibrary
            : text.removeFromRepository}
      </Button>

      {dialog === "add" && (
        <PlaceDialog
          title={text.addConfirmTitle}
          description={text.addConfirm}
          confirmLabel={text.addToRepository}
          categories={categories}
          onConfirm={add}
          onClose={() => setDialog(null)}
        />
      )}
      {dialog === "move" && (
        <PlaceDialog
          title={messages.library.moveTitle}
          confirmLabel={messages.library.move}
          categories={categories}
          current={document.category_id}
          onConfirm={move}
          onClose={() => setDialog(null)}
        />
      )}
      {dialog === "remove" && (
        <ConfirmDialog
          title={deleting ? text.deleteConfirmTitle : text.removeConfirmTitle}
          description={deleting ? text.deleteConfirm : text.removeConfirm}
          confirmLabel={deleting ? text.deleteFromLibrary : text.removeFromRepository}
          danger
          busy={busy}
          onConfirm={() => void remove()}
          onClose={() => setDialog(null)}
        />
      )}
    </>
  );
}
