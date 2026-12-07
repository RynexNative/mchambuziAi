import { Check, Copy, Wand2 } from "lucide-react";
import { useState } from "react";
import { useMessages } from "../../i18n/use-language";
import { fill } from "../../lib/format";
import { generatePassword, MAX_PASSWORD_LENGTH, MIN_PASSWORD_LENGTH } from "../../lib/password";
import { Button } from "../ui/button";
import { TextField } from "./fields";

/** A password an admin sets for someone else: visible, with Generate and Copy. */
export function NewPasswordField({
  value,
  onChange,
  error,
}: {
  value: string;
  onChange: (value: string) => void;
  error?: string | null;
}) {
  const text = useMessages().app;
  const [copied, setCopied] = useState(false);

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(value);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      // clipboard blocked: the password is visible and can be copied by hand
    }
  };

  return (
    <div className="flex items-end gap-2">
      <TextField
        label={text.users.password}
        hint={fill(text.users.passwordHelp, { min: MIN_PASSWORD_LENGTH })}
        error={error ?? undefined}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        minLength={MIN_PASSWORD_LENGTH}
        maxLength={MAX_PASSWORD_LENGTH}
        autoComplete="new-password"
        spellCheck={false}
        className="flex-1 font-mono"
        required
      />
      <div className="mb-6 flex gap-1">
        <Button variant="outline" size="sm" onClick={() => onChange(generatePassword())}>
          <Wand2 aria-hidden="true" className="size-4" />
          {text.users.generate}
        </Button>
        <Button
          variant="ghost"
          size="sm"
          onClick={copy}
          disabled={!value}
          aria-label={copied ? text.actions.copied : text.actions.copy}
        >
          {copied ? (
            <Check aria-hidden="true" className="size-4" />
          ) : (
            <Copy aria-hidden="true" className="size-4" />
          )}
        </Button>
      </div>
    </div>
  );
}
