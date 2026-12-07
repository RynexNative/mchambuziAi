import { useMemo } from "react";
import { institutionsApi } from "../../api/endpoints";
import { useResource } from "../../hooks/use-resource";
import type { InstitutionSummary } from "../../types/accounts";

/** Institutions with their counts (platform admins only; pass enabled=false otherwise). */
export function useInstitutions(enabled: boolean) {
  const resource = useResource(enabled ? "institutions" : null, (signal) =>
    institutionsApi.list({ signal }),
  );
  const byId = useMemo(
    () => new Map<string, InstitutionSummary>((resource.data ?? []).map((i) => [i.id, i])),
    [resource.data],
  );
  return { ...resource, institutions: resource.data ?? [], byId };
}
