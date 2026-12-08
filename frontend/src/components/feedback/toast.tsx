import { CheckCircle2, AlertTriangle } from "lucide-react";
import { useCallback, useMemo, useState, type ReactNode } from "react";
import { cn } from "../../lib/cn";
import { ToastContext, type Notify, type ToastTone } from "./toast-context";

interface Toast {
  id: number;
  text: string;
  tone: ToastTone;
}

const VISIBLE_MS = 4000;

/** Short confirmations ("Document uploaded") in a polite live region. */
export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([]);

  const notify = useCallback<Notify>((text, tone = "success") => {
    const id = Date.now() + Math.random();
    setToasts((current) => [...current.slice(-2), { id, text, tone }]);
    setTimeout(() => setToasts((current) => current.filter((t) => t.id !== id)), VISIBLE_MS);
  }, []);

  const value = useMemo(() => notify, [notify]);
  return (
    <ToastContext value={value}>
      {children}
      <div
        aria-live="polite"
        className="pointer-events-none fixed inset-x-0 bottom-4 z-50 flex flex-col items-center gap-2 px-4"
      >
        {toasts.map((toast) => (
          <div
            key={toast.id}
            className={cn(
              "flex items-center gap-2 rounded-full px-4 py-2.5 text-sm font-medium shadow-lg",
              toast.tone === "success"
                ? "bg-spine text-white ring-1 ring-white/10"
                : "bg-danger-700 text-on-inverse",
            )}
          >
            {toast.tone === "success" ? (
              <CheckCircle2 aria-hidden="true" className="size-4 text-brand-300" />
            ) : (
              <AlertTriangle aria-hidden="true" className="size-4" />
            )}
            {toast.text}
          </div>
        ))}
      </div>
    </ToastContext>
  );
}
