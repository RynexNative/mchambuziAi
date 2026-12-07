/** Same minimum as the API (backend/app/schemas/auth.py MIN_PASSWORD_LENGTH). */
export const MIN_PASSWORD_LENGTH = 10;
export const MAX_PASSWORD_LENGTH = 1024;

// No look-alike characters (0/O, 1/l/I), so a password read aloud or copied by hand works.
const ALPHABET = "abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789";

/** A random password from the browser's secure random source. */
export function generatePassword(length = 14): string {
  const values = crypto.getRandomValues(new Uint32Array(length));
  return Array.from(values, (value) => ALPHABET[value % ALPHABET.length]).join("");
}
