import type { Messages } from "../../../i18n/messages/en";
import { buildMailtoLink } from "../../../lib/mailto";

/**
 * The email draft for a demo request. There is no backend endpoint for leads, so the
 * request goes out through the visitor's own mail client and nothing is stored here.
 */
export function demoRequestLink(
  visitorEmail: string,
  contactEmail: string,
  text: Messages["demo"],
): string {
  return buildMailtoLink({
    to: contactEmail,
    subject: text.mailSubject,
    body: text.mailBody.replace("{email}", visitorEmail.trim()),
  });
}
