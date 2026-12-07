import { useState, type FormEvent } from "react";
import { institutionsApi } from "../../api/endpoints";
import { Alert } from "../../components/feedback/states";
import { TextField } from "../../components/form/fields";
import { NewPasswordField } from "../../components/form/new-password-field";
import { Button } from "../../components/ui/button";
import { Dialog } from "../../components/ui/dialog";
import { useMessages } from "../../i18n/use-language";
import { isValidEmail, MAX_EMAIL_LENGTH } from "../../lib/email";
import { generatePassword, MIN_PASSWORD_LENGTH } from "../../lib/password";
import type { InstitutionCreated } from "../../types/accounts";
import { accountErrorText } from "../admin/people/account-errors";
import { Credentials } from "../admin/people/credentials";

const MAX_NAME_LENGTH = 255;

/** A new institution and its first admin, created together. */
export function CreateInstitutionDialog({
  onCreated,
  onClose,
}: {
  onCreated: (created: InstitutionCreated) => void;
  onClose: () => void;
}) {
  const text = useMessages().app;
  const [name, setName] = useState("");
  const [adminEmail, setAdminEmail] = useState("");
  const [adminName, setAdminName] = useState("");
  const [password, setPassword] = useState(generatePassword);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [created, setCreated] = useState<InstitutionCreated | null>(null);
  const valid =
    name.trim().length > 0 && isValidEmail(adminEmail) && password.length >= MIN_PASSWORD_LENGTH;

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    if (!valid) return;
    setBusy(true);
    setError(null);
    try {
      const result = await institutionsApi.create({
        name: name.trim(),
        admin_email: adminEmail.trim(),
        admin_password: password,
        admin_full_name: adminName.trim() || null,
      });
      setCreated(result);
      onCreated(result);
    } catch (caught) {
      setError(accountErrorText(caught, text));
    } finally {
      setBusy(false);
    }
  };

  if (created) {
    return (
      <Dialog
        title={text.institutions.created}
        description={created.institution.name}
        onClose={onClose}
        footer={<Button onClick={onClose}>{text.actions.close}</Button>}
      >
        <Credentials email={created.admin.email} password={password} />
      </Dialog>
    );
  }

  return (
    <Dialog
      title={text.institutions.add}
      onClose={onClose}
      wide
      footer={
        <>
          <Button variant="outline" onClick={onClose}>
            {text.actions.cancel}
          </Button>
          <Button type="submit" form="create-institution" busy={busy} disabled={!valid}>
            {text.institutions.add}
          </Button>
        </>
      }
    >
      <form id="create-institution" onSubmit={submit} className="flex flex-col gap-4" noValidate>
        <TextField
          label={text.institutions.name}
          required
          maxLength={MAX_NAME_LENGTH}
          value={name}
          onChange={(event) => setName(event.target.value)}
          autoFocus
        />
        <fieldset className="flex flex-col gap-4 rounded-2xl bg-canvas p-4">
          <legend className="px-1 text-sm font-semibold text-ink-950">
            {text.institutions.adminSection}
          </legend>
          <p className="-mt-2 text-xs text-ink-400">{text.institutions.adminSectionNote}</p>
          <div className="grid gap-4 sm:grid-cols-2">
            <TextField
              label={text.users.email}
              type="email"
              required
              maxLength={MAX_EMAIL_LENGTH}
              value={adminEmail}
              onChange={(event) => setAdminEmail(event.target.value)}
            />
            <TextField
              label={text.users.fullName}
              maxLength={200}
              value={adminName}
              onChange={(event) => setAdminName(event.target.value)}
            />
          </div>
          <NewPasswordField value={password} onChange={setPassword} />
        </fieldset>
        {error && <Alert tone="error">{error}</Alert>}
      </form>
    </Dialog>
  );
}
