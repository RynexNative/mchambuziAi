import { routes } from "../../lib/routes";
import type { Me, UserRole } from "../../types/accounts";

export const isInstitutionAdmin = (me: Me): boolean => me.role === "admin";
export const isPlatformAdmin = (me: Me): boolean => me.role === "platform_admin";
/** Lecturers and institution admins work with documents; platform admins never do. */
export const worksWithDocuments = (me: Me): boolean => me.role !== "platform_admin";

/** Where each role lands after login. */
export function homePath(role: UserRole): string {
  return role === "platform_admin" ? routes.institutions : routes.dashboard;
}
