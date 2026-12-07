import type { ReactNode } from "react";
import { Navigate, Outlet, useLocation } from "react-router";
import { Alert, LoadingState } from "../../components/feedback/states";
import { Button } from "../../components/ui/button";
import { useMessages } from "../../i18n/use-language";
import { routes, withQuery } from "../../lib/routes";
import type { Me } from "../../types/accounts";
import { homePath } from "./roles";
import { useAuth } from "./use-auth";

/** Signed-in area. Others go to the login page and come back here afterwards. */
export function RequireAuth() {
  const { status, retry } = useAuth();
  const location = useLocation();
  const messages = useMessages().app;

  if (status === "loading") return <LoadingState />;
  if (status === "unreachable") {
    return (
      <div className="mx-auto max-w-md p-8">
        <Alert
          tone="error"
          action={
            <Button variant="outline" size="xs" onClick={retry}>
              {messages.actions.retry}
            </Button>
          }
        >
          {messages.states.networkError}
        </Alert>
      </div>
    );
  }
  if (status === "signed-out") {
    const next = `${location.pathname}${location.search}`;
    return <Navigate to={withQuery(routes.login, { next })} replace />;
  }
  return <Outlet />;
}

/** A page only some roles may open. Others see a calm "no access" message. */
export function RequireRole({
  allow,
  children,
}: {
  allow: (me: Me) => boolean;
  children: ReactNode;
}) {
  const { me } = useAuth();
  const text = useMessages().app.states.forbidden;
  if (me === null) return null;
  if (!allow(me)) return <Alert tone="warning">{text}</Alert>;
  return children;
}

/** `/app` itself: send each role to its home. */
export function AppIndex() {
  const { me } = useAuth();
  return me ? <Navigate to={homePath(me.role)} replace /> : null;
}
