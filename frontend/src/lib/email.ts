export const MAX_EMAIL_LENGTH = 320;

/** The same rule the API applies (backend/app/schemas/auth.py): local@domain.tld, no spaces. */
export function isValidEmail(value: string): boolean {
  const email = value.trim();
  if (email.length === 0 || email.length > MAX_EMAIL_LENGTH || /\s/.test(email)) {
    return false;
  }
  const [local, domain, ...rest] = email.split("@");
  return rest.length === 0 && Boolean(local) && Boolean(domain?.includes("."));
}
