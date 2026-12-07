import { useContext } from "react";
import { AuthContext, type AuthContextValue } from "./auth-context";

export function useAuth(): AuthContextValue {
  const value = useContext(AuthContext);
  if (value === null) throw new Error("useAuth must be used inside <AuthProvider>");
  return value;
}

/** The signed-in account. Only for screens behind <RequireAuth>. */
export function useMe() {
  const { me } = useAuth();
  if (me === null) throw new Error("useMe needs a signed-in user");
  return me;
}
