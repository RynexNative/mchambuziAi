import { ArrowRight } from "lucide-react";
import { useId } from "react";
import { buttonClasses } from "../../../components/ui/button-styles";
import { cn } from "../../../lib/cn";
import { useMessages } from "../../../i18n/use-language";
import { MAX_EMAIL_LENGTH } from "../../../lib/email";
import { useDemoRequest } from "./use-demo-request";

export function DemoRequestForm() {
  const { demo } = useMessages();
  const { email, error, updateEmail, submit } = useDemoRequest();
  const inputId = useId();
  const errorId = useId();

  return (
    <form noValidate onSubmit={submit} className="w-full max-w-md">
      <label htmlFor={inputId} className="sr-only">
        {demo.emailLabel}
      </label>
      <div className="flex items-center gap-2 rounded-full bg-surface p-1.5 shadow-lg ring-4 ring-white/30">
        <input
          id={inputId}
          type="email"
          autoComplete="email"
          required
          maxLength={MAX_EMAIL_LENGTH}
          value={email}
          onChange={(event) => updateEmail(event.target.value)}
          placeholder={demo.emailPlaceholder}
          aria-invalid={error !== null}
          aria-describedby={error ? errorId : undefined}
          className="min-w-0 flex-1 bg-transparent px-4 text-sm text-ink-950 placeholder:text-ink-400 focus:outline-none"
        />
        <button type="submit" className={cn(buttonClasses("dark", "sm"), "h-10 shrink-0")}>
          {demo.submit} <ArrowRight className="size-4" aria-hidden="true" />
        </button>
      </div>
      {error && (
        <p id={errorId} role="alert" className="mt-2 px-4 text-xs text-white">
          {error}
        </p>
      )}
    </form>
  );
}
