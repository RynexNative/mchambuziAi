import { AlertTriangle, CheckCircle2, Info, LoaderCircle, type LucideIcon } from "lucide-react";
import type { ReactNode } from "react";
import { errorText } from "../../api/error-text";
import { useMessages } from "../../i18n/use-language";
import { cn } from "../../lib/cn";
import { Button } from "../ui/button";

type AlertTone = "info" | "success" | "warning" | "error";

const ALERT: Record<AlertTone, { className: string; icon: LucideIcon }> = {
  info: { className: "bg-tint text-ink-800", icon: Info },
  success: { className: "bg-success-50 text-success-700", icon: CheckCircle2 },
  warning: { className: "bg-warning-50 text-warning-700", icon: AlertTriangle },
  error: { className: "bg-danger-50 text-danger-700", icon: AlertTriangle },
};

export function Alert({
  tone = "info",
  title,
  children,
  action,
  className,
}: {
  tone?: AlertTone;
  title?: ReactNode;
  children?: ReactNode;
  action?: ReactNode;
  className?: string;
}) {
  const { className: toneClass, icon: Icon } = ALERT[tone];
  return (
    <div
      role={tone === "error" ? "alert" : "status"}
      className={cn("flex gap-3 rounded-xl px-4 py-3 text-sm", toneClass, className)}
    >
      <Icon aria-hidden="true" className="mt-0.5 size-4 shrink-0" />
      <div className="min-w-0 flex-1">
        {title && <p className="font-semibold">{title}</p>}
        {children && (
          <div className={cn(title ? "mt-0.5" : null, "leading-relaxed")}>{children}</div>
        )}
      </div>
      {action && <div className="shrink-0">{action}</div>}
    </div>
  );
}

/** A failed load, in friendly words, with a retry button. */
export function ErrorState({ error, onRetry }: { error: unknown; onRetry?: () => void }) {
  const messages = useMessages();
  return (
    <Alert
      tone="error"
      action={
        onRetry && (
          <Button variant="outline" size="xs" onClick={onRetry}>
            {messages.app.actions.retry}
          </Button>
        )
      }
    >
      {errorText(error, messages.app.states)}
    </Alert>
  );
}

export function LoadingState({ label }: { label?: string }) {
  const loading = useMessages().app.states.loading;
  return (
    <div role="status" className="flex items-center gap-2 px-5 py-10 text-sm text-ink-400">
      <LoaderCircle aria-hidden="true" className="size-4 animate-spin" />
      {label ?? loading}
    </div>
  );
}

export function EmptyState({
  icon: Icon,
  children,
  action,
}: {
  icon: LucideIcon;
  children: ReactNode;
  action?: ReactNode;
}) {
  return (
    <div className="flex flex-col items-center gap-3 px-6 py-14 text-center">
      <span className="flex size-12 items-center justify-center rounded-2xl bg-tint text-brand-600">
        <Icon aria-hidden="true" className="size-5" />
      </span>
      <p className="max-w-md text-sm leading-relaxed text-ink-600">{children}</p>
      {action}
    </div>
  );
}
