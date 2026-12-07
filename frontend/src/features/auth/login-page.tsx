import { useState, type FormEvent } from "react";
import { Navigate, useNavigate, useSearchParams } from "react-router";
import { ApiError } from "../../api/client";
import { errorText } from "../../api/error-text";
import { session } from "../../api/session";
import { Logo } from "../../components/brand/logo";
import { Disclaimer } from "../../components/disclaimer";
import { Alert } from "../../components/feedback/states";
import { PasswordField, TextField } from "../../components/form/fields";
import { LanguageToggle } from "../../components/language-toggle";
import { Button } from "../../components/ui/button";
import { useMessages } from "../../i18n/use-language";
import { MAX_EMAIL_LENGTH } from "../../lib/email";
import { routes } from "../../lib/routes";
import { homePath } from "./roles";
import { useAuth } from "./use-auth";

/** Only same-site app paths are accepted as "where to go after login". */
function safeNext(next: string | null): string | null {
  return next && next.startsWith("/app") && !next.startsWith("//") ? next : null;
}

export function LoginPage() {
  const messages = useMessages().app;
  const text = messages.login;
  const { status, me, logIn } = useAuth();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const next = safeNext(params.get("next"));
  const expired = session.endReason() === "expired";

  if (status === "signed-in" && me) return <Navigate to={next ?? homePath(me.role)} replace />;

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const account = await logIn(email, password);
      navigate(next ?? homePath(account.role), { replace: true });
    } catch (caught) {
      if (caught instanceof ApiError && caught.status === 401) setError(text.wrong);
      else if (caught instanceof ApiError && caught.status === 403) setError(text.disabled);
      else setError(errorText(caught, messages.states));
      setBusy(false);
    }
  };

  return (
    <div className="flex min-h-svh flex-col">
      <header className="flex items-center justify-between px-5 py-4 sm:px-8">
        <Logo />
        <LanguageToggle />
      </header>
      <main id="main" className="flex flex-1 items-center justify-center px-4 py-10">
        <div className="w-full max-w-sm">
          <h1 className="font-display text-4xl text-ink-950">{text.title}</h1>
          <p className="mt-2 text-sm text-ink-600">{text.subtitle}</p>
          <form
            onSubmit={submit}
            className="mt-6 flex flex-col gap-4 rounded-2xl bg-surface p-6 ring-1 ring-line"
            noValidate
          >
            {expired && !error && <Alert tone="warning">{messages.states.sessionEnded}</Alert>}
            {error && <Alert tone="error">{error}</Alert>}
            <TextField
              label={text.email}
              type="email"
              autoComplete="username"
              inputMode="email"
              required
              maxLength={MAX_EMAIL_LENGTH}
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              autoFocus
            />
            <PasswordField
              label={text.password}
              autoComplete="current-password"
              required
              maxLength={1024}
              value={password}
              onChange={(event) => setPassword(event.target.value)}
            />
            <Button
              type="submit"
              size="md"
              busy={busy}
              disabled={!email.trim() || !password}
              className="mt-1 w-full"
            >
              {busy ? text.submitting : text.submit}
            </Button>
            <p className="text-center text-xs text-ink-400">{text.noAccount}</p>
          </form>
          <p className="mt-6 text-center text-xs text-ink-400">
            <a href={routes.home} className="underline-offset-2 hover:underline">
              ← {text.backHome}
            </a>
          </p>
        </div>
      </main>
      <footer className="px-5 py-4 text-center text-xs text-ink-400">
        <Disclaimer />
      </footer>
    </div>
  );
}
