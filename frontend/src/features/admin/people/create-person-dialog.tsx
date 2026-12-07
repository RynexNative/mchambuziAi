import { useState, type FormEvent } from "react";
import { usersApi } from "../../../api/endpoints";
import { Alert } from "../../../components/feedback/states";
import { SelectField, TextField } from "../../../components/form/fields";
import { NewPasswordField } from "../../../components/form/new-password-field";
import { Button } from "../../../components/ui/button";
import { Dialog } from "../../../components/ui/dialog";
import { useMessages } from "../../../i18n/use-language";
import { isValidEmail, MAX_EMAIL_LENGTH } from "../../../lib/email";
import { generatePassword, MIN_PASSWORD_LENGTH } from "../../../lib/password";
import type { AssignableRole, InstitutionSummary, User } from "../../../types/accounts";
import { accountErrorText } from "./account-errors";
import { Credentials } from "./credentials";

/**
 * Add a person. Institution admins add to their own institution; platform admins choose one.
 * After saving, the email and password are shown once so they can be passed on.
 */
export function CreatePersonDialog({
  institutions,
  defaultInstitutionId,
  onCreated,
  onClose,
}: {
  /** Given only to platform admins, who must pick the institution. */
  institutions?: InstitutionSummary[];
  defaultInstitutionId?: string;
  onCreated: (user: User) => void;
  onClose: () => void;
}) {
  const text = useMessages().app;
  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [role, setRole] = useState<AssignableRole>("lecturer");
  const [institutionId, setInstitutionId] = useState(defaultInstitutionId ?? "");
  const [password, setPassword] = useState(generatePassword);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [created, setCreated] = useState<User | null>(null);

  const valid =
    isValidEmail(email) &&
    password.length >= MIN_PASSWORD_LENGTH &&
    (!institutions || institutionId !== "");

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    if (!valid) return;
    setBusy(true);
    setError(null);
    try {
      const user = await usersApi.create({
        email: email.trim(),
        password,
        full_name: fullName.trim() || null,
        role,
        institution_id: institutions ? institutionId : undefined,
      });
      setCreated(user);
      onCreated(user);
    } catch (caught) {
      setError(accountErrorText(caught, text));
    } finally {
      setBusy(false);
    }
  };

  if (created) {
    return (
      <Dialog
        title={text.users.created}
        onClose={onClose}
        footer={<Button onClick={onClose}>{text.actions.close}</Button>}
      >
        <Credentials email={created.email} password={password} />
      </Dialog>
    );
  }

  return (
    <Dialog
      title={text.users.add}
      onClose={onClose}
      wide
      footer={
        <>
          <Button variant="outline" onClick={onClose}>
            {text.actions.cancel}
          </Button>
          <Button type="submit" form="create-person" busy={busy} disabled={!valid}>
            {text.users.add}
          </Button>
        </>
      }
    >
      <form id="create-person" onSubmit={submit} className="grid gap-4 sm:grid-cols-2" noValidate>
        <TextField
          label={text.users.email}
          type="email"
          required
          maxLength={MAX_EMAIL_LENGTH}
          value={email}
          onChange={(event) => setEmail(event.target.value)}
          autoFocus
        />
        <TextField
          label={text.users.fullName}
          maxLength={200}
          value={fullName}
          onChange={(event) => setFullName(event.target.value)}
        />
        <SelectField
          label={text.users.role}
          value={role}
          onChange={(event) => setRole(event.target.value as AssignableRole)}
        >
          <option value="lecturer">{text.roles.lecturer}</option>
          <option value="admin">{text.roles.admin}</option>
        </SelectField>
        {institutions && (
          <SelectField
            label={text.users.institution}
            value={institutionId}
            onChange={(event) => setInstitutionId(event.target.value)}
            required
          >
            <option value="">{text.users.chooseInstitution}</option>
            {institutions.map((institution) => (
              <option key={institution.id} value={institution.id}>
                {institution.name}
              </option>
            ))}
          </SelectField>
        )}
        <div className="sm:col-span-2">
          <NewPasswordField value={password} onChange={setPassword} />
        </div>
        {error && (
          <Alert tone="error" className="sm:col-span-2">
            {error}
          </Alert>
        )}
      </form>
    </Dialog>
  );
}
