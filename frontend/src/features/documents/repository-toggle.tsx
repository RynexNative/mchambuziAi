import { Library } from "lucide-react";
import { useState } from "react";
import { repositoryApi } from "../../api/endpoints";
import { errorText } from "../../api/error-text";
import { useToast } from "../../components/feedback/toast-context";
import { Button } from "../../components/ui/button";
import { ConfirmDialog } from "../../components/ui/dialog";
import { useMessages } from "../../i18n/use-language";
import type { Document } from "../../types/contracts";

/** Admin action on a document: add it to the comparison repository, or take it out. */
export function RepositoryToggle({
  document,
  onChanged,
}: {
  document: Document;
  onChanged: (document: Document) => void;
}) {
  const messages = useMessages().app;
  const text = messages.document;
  const toast = useToast();
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);
  const adding = !document.in_repository;

  const apply = async () => {
    setBusy(true);
    try {
      if (adding) {
        onChanged(await repositoryApi.add(document.id));
        toast(text.added);
      } else {
        await repositoryApi.remove(document.id);
        onChanged({ ...document, in_repository: false });
        toast(text.removed);
      }
      setConfirming(false);
    } catch (caught) {
      toast(errorText(caught, messages.states), "error");
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <Button
        variant="outline"
        onClick={() => setConfirming(true)}
        disabled={document.status === "failed"}
      >
        <Library aria-hidden="true" className="size-4" />
        {adding ? text.addToRepository : text.removeFromRepository}
      </Button>
      {confirming && (
        <ConfirmDialog
          title={adding ? text.addConfirmTitle : text.removeConfirmTitle}
          description={adding ? text.addConfirm : text.removeConfirm}
          confirmLabel={adding ? text.addToRepository : text.removeFromRepository}
          danger={!adding}
          busy={busy}
          onConfirm={apply}
          onClose={() => setConfirming(false)}
        />
      )}
    </>
  );
}
