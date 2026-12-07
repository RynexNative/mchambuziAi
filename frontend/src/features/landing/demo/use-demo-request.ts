import { useState, type FormEvent } from "react";
import { useMessages } from "../../../i18n/use-language";
import { config } from "../../../lib/config";
import { isValidEmail } from "../../../lib/email";
import { demoRequestLink } from "./demo-request";

/** Form state for "Request a demo": validates, then opens the visitor's mail client. */
export function useDemoRequest() {
  const { demo } = useMessages();
  const [email, setEmail] = useState("");
  const [error, setError] = useState<string | null>(null);

  function updateEmail(value: string) {
    setEmail(value);
    setError(null);
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!isValidEmail(email)) {
      setError(demo.invalidEmail);
      return;
    }
    window.location.assign(demoRequestLink(email, config.contactEmail, demo));
  }

  return { email, error, updateEmail, submit };
}
