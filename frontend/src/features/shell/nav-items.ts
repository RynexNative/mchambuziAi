import {
  Activity,
  Building2,
  FileText,
  Gauge,
  Library,
  Users,
  type LucideIcon,
} from "lucide-react";
import type { AppMessages } from "../../i18n/messages/app-en";
import { routes } from "../../lib/routes";
import type { UserRole } from "../../types/accounts";

export interface NavItem {
  to: string;
  label: string;
  icon: LucideIcon;
}

export interface NavGroup {
  /** Shown only when a role has more than one group. */
  label: string;
  items: NavItem[];
}

/** Main navigation for each role, grouped. Platform admins never see document screens. */
export function navGroups(role: UserRole, text: AppMessages["nav"]): NavGroup[] {
  const dashboard = { to: routes.dashboard, label: text.dashboard, icon: Gauge };
  const documents = { to: routes.documents, label: text.documents, icon: FileText };
  const people = { to: routes.users, label: text.users, icon: Users };
  const activity = { to: routes.activity, label: text.activity, icon: Activity };
  switch (role) {
    case "lecturer":
      return [{ label: text.groupChecking, items: [dashboard, documents] }];
    case "admin":
      return [
        {
          label: text.groupChecking,
          items: [dashboard, { ...documents, label: text.documentsAdmin }],
        },
        {
          label: text.groupManaging,
          items: [
            { to: routes.repository, label: text.repository, icon: Library },
            people,
            activity,
          ],
        },
      ];
    case "platform_admin":
      return [
        {
          label: text.groupPlatform,
          items: [
            { to: routes.institutions, label: text.institutions, icon: Building2 },
            people,
            activity,
          ],
        },
      ];
  }
}
