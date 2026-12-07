import { createContext, useContext } from "react";

export type ToastTone = "success" | "error";
export type Notify = (text: string, tone?: ToastTone) => void;

export const ToastContext = createContext<Notify | null>(null);

export function useToast(): Notify {
  const notify = useContext(ToastContext);
  if (notify === null) throw new Error("useToast must be used inside <ToastProvider>");
  return notify;
}
