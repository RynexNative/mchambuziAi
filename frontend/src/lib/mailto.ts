export interface MailDraft {
  to: string;
  subject: string;
  body: string;
}

/** A `mailto:` link that opens the user's mail client with the draft filled in. */
export function buildMailtoLink({ to, subject, body }: MailDraft): string {
  const query = new URLSearchParams({ subject, body }).toString().replaceAll("+", "%20");
  return `mailto:${encodeURIComponent(to)}?${query}`;
}
