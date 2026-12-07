/**
 * The signed-in session: one access token, kept in localStorage so a reload keeps you signed in.
 * Components subscribe to changes (login, logout, expiry) through `subscribe`.
 */

const TOKEN_KEY = "session-token";

export type SessionEndReason = "logout" | "expired";

type Listener = () => void;

const listeners = new Set<Listener>();
let endReason: SessionEndReason | null = null;

function readToken(): string | null {
  try {
    return localStorage.getItem(TOKEN_KEY);
  } catch {
    return null; // storage blocked (private mode): behave as signed out
  }
}

function writeToken(token: string | null): void {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token);
    else localStorage.removeItem(TOKEN_KEY);
  } catch {
    // ignore: the session then lasts until the page is closed
  }
}

/** Seconds since the epoch at which the token expires, or null if it cannot be read. */
export function tokenExpiry(token: string): number | null {
  try {
    const payload = JSON.parse(atob(token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/")));
    return typeof payload.exp === "number" ? payload.exp : null;
  } catch {
    return null;
  }
}

function notify(): void {
  listeners.forEach((listener) => listener());
}

export const session = {
  /** The current token, or null when signed out or expired. */
  token(): string | null {
    const token = readToken();
    if (token === null) return null;
    const expiry = tokenExpiry(token);
    if (expiry !== null && expiry * 1000 <= Date.now()) {
      writeToken(null);
      endReason = "expired";
      return null;
    }
    return token;
  },

  start(token: string): void {
    writeToken(token);
    endReason = null;
    notify();
  },

  end(reason: SessionEndReason): void {
    if (readToken() === null && endReason !== null) return;
    writeToken(null);
    endReason = reason;
    notify();
  },

  /** Why the last session ended, so the login screen can say "your session has ended". */
  endReason(): SessionEndReason | null {
    return endReason;
  },

  subscribe(listener: Listener): () => void {
    listeners.add(listener);
    return () => listeners.delete(listener);
  },
};
