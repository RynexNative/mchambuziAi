import { Eye, EyeOff } from "lucide-react";
import {
  useId,
  useState,
  type InputHTMLAttributes,
  type ReactNode,
  type SelectHTMLAttributes,
} from "react";
import { useMessages } from "../../i18n/use-language";
import { cn } from "../../lib/cn";

const CONTROL =
  "h-11 w-full rounded-xl bg-surface px-3.5 text-sm text-ink-950 ring-1 ring-line " +
  "placeholder:text-ink-400 focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-500 " +
  "disabled:bg-canvas disabled:text-ink-400 aria-invalid:ring-danger-600";

interface FieldShellProps {
  label: ReactNode;
  hint?: ReactNode;
  error?: ReactNode;
  className?: string;
  children: (ids: { inputId: string; describedBy: string | undefined }) => ReactNode;
}

/** Label, control, hint and error, wired together for screen readers. */
function FieldShell({ label, hint, error, className, children }: FieldShellProps) {
  const inputId = useId();
  const hintId = `${inputId}-hint`;
  const errorId = `${inputId}-error`;
  const describedBy = [hint ? hintId : null, error ? errorId : null].filter(Boolean).join(" ");
  return (
    <div className={cn("flex flex-col gap-1.5", className)}>
      <label htmlFor={inputId} className="text-sm font-medium text-ink-800">
        {label}
      </label>
      {children({ inputId, describedBy: describedBy || undefined })}
      {hint && !error && (
        <p id={hintId} className="text-xs text-ink-400">
          {hint}
        </p>
      )}
      {error && (
        <p id={errorId} role="alert" className="text-xs font-medium text-danger-700">
          {error}
        </p>
      )}
    </div>
  );
}

type FieldProps = { label: ReactNode; hint?: ReactNode; error?: ReactNode; className?: string };

export function TextField({
  label,
  hint,
  error,
  className,
  ...input
}: FieldProps & InputHTMLAttributes<HTMLInputElement>) {
  return (
    <FieldShell label={label} hint={hint} error={error} className={className}>
      {({ inputId, describedBy }) => (
        <input
          id={inputId}
          aria-describedby={describedBy}
          aria-invalid={error ? true : undefined}
          className={CONTROL}
          {...input}
        />
      )}
    </FieldShell>
  );
}

export function PasswordField({
  label,
  hint,
  error,
  className,
  ...input
}: FieldProps & Omit<InputHTMLAttributes<HTMLInputElement>, "type">) {
  const [visible, setVisible] = useState(false);
  const text = useMessages().app.login;
  return (
    <FieldShell label={label} hint={hint} error={error} className={className}>
      {({ inputId, describedBy }) => (
        <div className="relative">
          <input
            id={inputId}
            type={visible ? "text" : "password"}
            aria-describedby={describedBy}
            aria-invalid={error ? true : undefined}
            className={cn(CONTROL, "pr-11")}
            {...input}
          />
          <button
            type="button"
            onClick={() => setVisible((v) => !v)}
            aria-label={visible ? text.hidePassword : text.showPassword}
            aria-pressed={visible}
            className="absolute inset-y-0 right-0 flex w-11 items-center justify-center rounded-r-xl text-ink-400 hover:text-ink-950 focus-visible:outline-2 focus-visible:outline-brand-500"
          >
            {visible ? <EyeOff className="size-4" /> : <Eye className="size-4" />}
          </button>
        </div>
      )}
    </FieldShell>
  );
}

export function SelectField({
  label,
  hint,
  error,
  className,
  children,
  ...select
}: FieldProps & SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <FieldShell label={label} hint={hint} error={error} className={className}>
      {({ inputId, describedBy }) => (
        <select
          id={inputId}
          aria-describedby={describedBy}
          aria-invalid={error ? true : undefined}
          className={CONTROL}
          {...select}
        >
          {children}
        </select>
      )}
    </FieldShell>
  );
}

/** Compact select for filter bars; the label is visually hidden. */
export function FilterSelect({
  label,
  className,
  children,
  ...select
}: { label: string } & SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <label className={cn("relative", className)}>
      <span className="sr-only">{label}</span>
      <select className={cn(CONTROL, "h-10 pr-8")} {...select}>
        {children}
      </select>
    </label>
  );
}
