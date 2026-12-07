import { useState, type FormEvent } from "react";
import { usersApi } from "../../../api/endpoints";
import { Alert } from "../../../components/feedback/states";
import { SelectField, TextField } from "../../../components/form/fields";
import { Button } from "../../../components/ui/button";
import { Dialog } from "../../../components/ui/dialog";
import { useMessages } from "../../../i18n/use-language";
import { fill } from "../../../lib/format";
import type { AssignableRole, User } from "../../../types/accounts";
import { accountErrorText } from "./account-errors";

/** Change a person's name and role. */
export function EditPersonDialog({
  user,
  onSaved,
  onClose,
}: {
  user: User;
  onSaved: (user: User) => void;
  onClose: () => void;
}) {
  const text = useMessages().app;
  const [fullName, setFullName] = useState(user.full_name ?? "");
  const [role, setRole] = useState<AssignableRole>(user.role === "admin" ? "admin" : "lecturer");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      onSaved(await usersApi.update(user.id, { full_name: fullName.trim() || null, role }));
    } catch (caught) {
      setError(accountErrorText(caught, text));
      setBusy(false);
    }
  };

  return (
    <Dialog
      title={fill(text.users.editTitle, { email: user.email })}
      onClose={onClose}
      footer={
        <>
          <Button variant="outline" onClick={onClose}>
            {text.actions.cancel}
          </Button>
          <Button type="submit" form="edit-person" busy={busy}>
            {text.actions.save}
          </Button>
        </>
      }
    >
      <form id="edit-person" onSubmit={submit} className="flex flex-col gap-4">
        <TextField
          label={text.users.fullName}
          maxLength={200}
          value={fullName}
          onChange={(event) => setFullName(event.target.value)}
          autoFocus
        />
        <SelectField
          label={text.users.role}
          value={role}
          onChange={(event) => setRole(event.target.value as AssignableRole)}
        >
          <option value="lecturer">{text.roles.lecturer}</option>
          <option value="admin">{text.roles.admin}</option>
        </SelectField>
        {error && <Alert tone="error">{error}</Alert>}
      </form>
    </Dialog>
  );
}
