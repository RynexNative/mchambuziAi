import { useState, type FormEvent } from "react";
import { ApiError } from "../../api/client";
import { authApi } from "../../api/endpoints";
import { errorText } from "../../api/error-text";
import { Alert } from "../../components/feedback/states";
import { useToast } from "../../components/feedback/toast-context";
import { PasswordField } from "../../components/form/fields";
import { Button } from "../../components/ui/button";
import { Card, CardHeader } from "../../components/ui/card";
import { PageHeader } from "../../components/ui/page-header";
import { useMessages } from "../../i18n/use-language";
import { fill } from "../../lib/format";
import { MAX_PASSWORD_LENGTH, MIN_PASSWORD_LENGTH } from "../../lib/password";
import { useAuth, useMe } from "../auth/use-auth";
import { PreferencesCard } from "./preferences-card";

/** Your details, and changing your own password (other sessions are logged out). */
export function AccountPage() {
  const me = useMe();
  const { replaceToken } = useAuth();
  const messages = useMessages().app;
  const text = messages.account;
  const toast = useToast();
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [repeat, setRepeat] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const mismatch = repeat.length > 0 && next !== repeat;
  const valid = current.length > 0 && next.length >= MIN_PASSWORD_LENGTH && next === repeat;

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    if (!valid) return;
    setBusy(true);
    setError(null);
    try {
      const { access_token } = await authApi.changePassword({
        current_password: current,
        new_password: next,
      });
      await replaceToken(access_token);
      setCurrent("");
      setNext("");
      setRepeat("");
      toast(text.changed);
    } catch (caught) {
      setError(
        caught instanceof ApiError && caught.status === 400
          ? text.wrongCurrent
          : errorText(caught, messages.states),
      );
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <PageHeader title={text.title} />
      <div className="grid items-start gap-6 lg:grid-cols-2">
        <div className="flex flex-col gap-6">
          <Card>
            <CardHeader title={text.details} />
            <dl className="grid grid-cols-[auto_1fr] gap-x-6 gap-y-3 px-5 py-4 text-sm">
              <dt className="text-ink-400">{messages.users.fullName}</dt>
              <dd className="text-ink-950">{me.full_name || "—"}</dd>
              <dt className="text-ink-400">{messages.users.email}</dt>
              <dd className="break-all text-ink-950">{me.email}</dd>
              <dt className="text-ink-400">{text.role}</dt>
              <dd className="text-ink-950">{messages.roles[me.role]}</dd>
              <dt className="text-ink-400">{text.institution}</dt>
              <dd className="text-ink-950">{me.institution_name ?? "—"}</dd>
            </dl>
          </Card>
          <PreferencesCard />
        </div>
        <Card>
          <CardHeader title={text.changePassword} />
          <form onSubmit={submit} className="flex flex-col gap-4 px-5 py-4" noValidate>
            <PasswordField
              label={text.currentPassword}
              autoComplete="current-password"
              maxLength={MAX_PASSWORD_LENGTH}
              value={current}
              onChange={(event) => setCurrent(event.target.value)}
            />
            <PasswordField
              label={text.newPassword}
              hint={fill(text.passwordRule, { min: MIN_PASSWORD_LENGTH })}
              autoComplete="new-password"
              minLength={MIN_PASSWORD_LENGTH}
              maxLength={MAX_PASSWORD_LENGTH}
              value={next}
              onChange={(event) => setNext(event.target.value)}
            />
            <PasswordField
              label={text.confirmPassword}
              autoComplete="new-password"
              maxLength={MAX_PASSWORD_LENGTH}
              value={repeat}
              error={mismatch ? text.mismatch : undefined}
              onChange={(event) => setRepeat(event.target.value)}
            />
            {error && <Alert tone="error">{error}</Alert>}
            <Button type="submit" busy={busy} disabled={!valid} className="self-start">
              {text.changePassword}
            </Button>
          </form>
        </Card>
      </div>
    </>
  );
}
