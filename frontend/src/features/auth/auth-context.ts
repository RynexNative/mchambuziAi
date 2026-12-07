import { createContext } from "react";
import type { Me } from "../../types/accounts";

/** "unreachable": a token exists but the account could not be loaded (network or server). */
export type AuthStatus = "loading" | "signed-out" | "signed-in" | "unreachable";

export interface AuthContextValue {
  status: AuthStatus;
  me: Me | null;
  logIn: (email: string, password: string) => Promise<Me>;
  logOut: () => void;
  /** Use a new token (after a password change) and reload the account. */
  replaceToken: (token: string) => Promise<void>;
  /** Try loading the account again after "unreachable". */
  retry: () => void;
}

export const AuthContext = createContext<AuthContextValue | null>(null);
