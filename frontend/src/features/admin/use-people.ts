import { useMemo } from "react";
import { usersApi } from "../../api/endpoints";
import { useResource } from "../../hooks/use-resource";
import type { User } from "../../types/accounts";

const MAX_PEOPLE = 200;

/** The institution's people, for "uploaded by" names and person filters. Admins only. */
export function usePeople(enabled: boolean) {
  const people = useResource(enabled ? "people" : null, (signal) =>
    usersApi.list({ offset: 0, limit: MAX_PEOPLE }, { signal }),
  );
  const byId = useMemo(
    () => new Map<string, User>((people.data?.items ?? []).map((user) => [user.id, user])),
    [people.data],
  );
  return { people: people.data?.items ?? [], byId };
}

export function displayName(user: Pick<User, "full_name" | "email"> | undefined): string {
  return user ? user.full_name || user.email : "—";
}
