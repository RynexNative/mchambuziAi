import { useState, type FormEvent } from "react";
import { usersApi } from "../../../api/endpoints";
import { Alert } from "../../../components/feedback/states";
import { NewPasswordField } from "../../../components/form/new-password-field";
import { Button } from "../../../components/ui/button";
import { Dialog } from "../../../components/ui/dialog";
import { useMessages } from "../../../i18n/use-language";
import { fill } from "../../../lib/format";
import { generatePassword, MIN_PASSWORD_LENGTH } from "../../../lib/password";
import type { User } from "../../../types/accounts";
import { accountErrorText } from "./account-errors";
import { Credentials } from "./credentials";

/** Set a new password for someone who forgot theirs; it is shown once to pass on. */
export function ResetPasswordDialog({
  user,
  onDone,
  onClose,
}: {
  user: User;
  onDone?: () => void;
  onClose: () => void;
}) {
  const text = useMessages().app;
  const [password, setPassword] = useState(generatePassword);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState(false);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await usersApi.resetPassword(user.id, password);
      setDone(true);
      onDone?.();
    } catch (caught) {
      setError(accountErrorText(caught, text));
    } finally {
      setBusy(false);
    }
  };

  if (done) {
    return (
      <Dialog
        title={text.users.reset}
        onClose={onClose}
        footer={<Button onClick={onClose}>{text.actions.close}</Button>}
      >
        <Credentials email={user.email} password={password} />
      </Dialog>
    );
  }

  return (
    <Dialog
      title={fill(text.users.resetTitle, { email: user.email })}
      description={text.users.resetNote}
      onClose={onClose}
      footer={
        <>
          <Button variant="outline" onClick={onClose}>
            {text.actions.cancel}
          </Button>
          <Button
            type="submit"
            form="reset-password"
            busy={busy}
            disabled={password.length < MIN_PASSWORD_LENGTH}
          >
            {text.users.resetPassword}
          </Button>
        </>
      }
    >
      <form id="reset-password" onSubmit={submit} className="flex flex-col gap-4">
        <NewPasswordField value={password} onChange={setPassword} />
        {error && <Alert tone="error">{error}</Alert>}
      </form>
    </Dialog>
  );
}
