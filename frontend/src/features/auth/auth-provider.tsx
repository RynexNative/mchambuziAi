import { useCallback, useEffect, useMemo, useState, type ReactNode } from "react";
import { authApi } from "../../api/endpoints";
import { session } from "../../api/session";
import type { Me } from "../../types/accounts";
import { AuthContext, type AuthStatus } from "./auth-context";

/** Knows who is signed in. Any 401 from the API ends the session everywhere at once. */
export function AuthProvider({ children }: { children: ReactNode }) {
  const [me, setMe] = useState<Me | null>(null);
  const [status, setStatus] = useState<AuthStatus>(() =>
    session.token() ? "loading" : "signed-out",
  );

  useEffect(
    () =>
      session.subscribe(() => {
        if (session.token() === null) {
          setMe(null);
          setStatus("signed-out");
        }
      }),
    [],
  );

  useEffect(() => {
    if (status !== "loading") return;
    const controller = new AbortController();
    authApi
      .me({ signal: controller.signal })
      .then((account) => {
        setMe(account);
        setStatus("signed-in");
      })
      .catch(() => {
        if (!controller.signal.aborted) setStatus(session.token() ? "unreachable" : "signed-out");
      });
    return () => controller.abort();
  }, [status]);

  const logIn = useCallback(async (email: string, password: string) => {
    const { access_token } = await authApi.login(email, password);
    session.start(access_token);
    const account = await authApi.me();
    setMe(account);
    setStatus("signed-in");
    return account;
  }, []);

  const logOut = useCallback(() => session.end("logout"), []);

  const replaceToken = useCallback(async (token: string) => {
    session.start(token);
    setMe(await authApi.me());
  }, []);

  const retry = useCallback(() => setStatus("loading"), []);

  const value = useMemo(
    () => ({ status, me, logIn, logOut, replaceToken, retry }),
    [status, me, logIn, logOut, replaceToken, retry],
  );
  return <AuthContext value={value}>{children}</AuthContext>;
}
