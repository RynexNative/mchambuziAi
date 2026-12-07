import {
  Activity,
  Building2,
  FileText,
  LayoutDashboard,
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

/** Main navigation for each role. Platform admins never see document screens. */
export function navItems(role: UserRole, text: AppMessages["nav"]): NavItem[] {
  const documents = { to: routes.documents, label: text.documents, icon: FileText };
  const people = { to: routes.users, label: text.users, icon: Users };
  const activity = { to: routes.activity, label: text.activity, icon: Activity };
  switch (role) {
    case "lecturer":
      return [documents];
    case "admin":
      return [
        documents,
        { to: routes.repository, label: text.repository, icon: Library },
        people,
        activity,
        { to: routes.overview, label: text.overview, icon: LayoutDashboard },
      ];
    case "platform_admin":
      return [
        { to: routes.institutions, label: text.institutions, icon: Building2 },
        people,
        activity,
      ];
  }
}
