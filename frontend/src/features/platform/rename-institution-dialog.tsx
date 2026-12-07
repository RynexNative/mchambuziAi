import { useState, type FormEvent } from "react";
import { institutionsApi } from "../../api/endpoints";
import { Alert } from "../../components/feedback/states";
import { TextField } from "../../components/form/fields";
import { Button } from "../../components/ui/button";
import { Dialog } from "../../components/ui/dialog";
import { useMessages } from "../../i18n/use-language";
import type { InstitutionSummary } from "../../types/accounts";
import { accountErrorText } from "../admin/people/account-errors";

export function RenameInstitutionDialog({
  institution,
  onSaved,
  onClose,
}: {
  institution: InstitutionSummary;
  onSaved: (institution: InstitutionSummary) => void;
  onClose: () => void;
}) {
  const text = useMessages().app;
  const [name, setName] = useState(institution.name);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    if (!name.trim()) return;
    setBusy(true);
    setError(null);
    try {
      onSaved(await institutionsApi.update(institution.id, { name: name.trim() }));
    } catch (caught) {
      setError(accountErrorText(caught, text));
      setBusy(false);
    }
  };

  return (
    <Dialog
      title={text.institutions.rename}
      onClose={onClose}
      footer={
        <>
          <Button variant="outline" onClick={onClose}>
            {text.actions.cancel}
          </Button>
          <Button type="submit" form="rename-institution" busy={busy} disabled={!name.trim()}>
            {text.actions.save}
          </Button>
        </>
      }
    >
      <form id="rename-institution" onSubmit={submit} className="flex flex-col gap-4">
        <TextField
          label={text.institutions.name}
          maxLength={255}
          value={name}
          onChange={(event) => setName(event.target.value)}
          autoFocus
        />
        {error && <Alert tone="error">{error}</Alert>}
      </form>
    </Dialog>
  );
}
