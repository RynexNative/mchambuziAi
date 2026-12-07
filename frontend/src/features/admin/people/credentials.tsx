import { Check, Copy } from "lucide-react";
import { useState } from "react";
import { Alert } from "../../../components/feedback/states";
import { Button } from "../../../components/ui/button";
import { useMessages } from "../../../i18n/use-language";
import { fill } from "../../../lib/format";

/** Email and password shown once after an account is created, with a Copy button. */
export function Credentials({ email, password }: { email: string; password: string }) {
  const text = useMessages().app;
  const [copied, setCopied] = useState(false);
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(`${email}\n${password}`);
      setCopied(true);
    } catch {
      // clipboard blocked: the details stay visible
    }
  };
  return (
    <div className="flex flex-col gap-3">
      <Alert tone="success">{fill(text.users.createdNote, { email })}</Alert>
      <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-2 rounded-xl bg-canvas p-4 text-sm">
        <dt className="text-ink-400">{text.users.email}</dt>
        <dd className="font-medium break-all text-ink-950">{email}</dd>
        <dt className="text-ink-400">{text.users.password}</dt>
        <dd className="font-mono font-medium break-all text-ink-950">{password}</dd>
      </dl>
      <Button variant="outline" onClick={copy} className="self-start">
        {copied ? (
          <Check aria-hidden="true" className="size-4" />
        ) : (
          <Copy aria-hidden="true" className="size-4" />
        )}
        {copied ? text.actions.copied : text.actions.copy}
      </Button>
    </div>
  );
}
