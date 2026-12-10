import { Building2, CalendarClock, FolderKanban, History, Users } from "lucide-react";

import { PERMISSIONS } from "@/lib/permissions";

/**
 * Sidebar entries and the permission each needs; the sidebar shows only the entries the
 * signed-in role may open (FR-13.1).
 */
export const NAVIGATION_ITEMS = Object.freeze([
  { to: "/projects", label: "Projects", icon: FolderKanban, permission: PERMISSIONS.VIEW_PROJECTS },
  { to: "/tasks", label: "Tasks", icon: CalendarClock, permission: PERMISSIONS.MANAGE_TASKS },
  {
    to: "/organisations",
    label: "Organisations",
    icon: Building2,
    permission: PERMISSIONS.MANAGE_ORGANISATIONS,
  },
  { to: "/audit-log", label: "Audit Log", icon: History, permission: PERMISSIONS.VIEW_AUDIT_LOG },
  { to: "/users", label: "Users", icon: Users, permission: PERMISSIONS.MANAGE_USERS },
]);

/**
 * First screen after sign-in: the first sidebar entry the role may open.
 * @param {(permission: string) => boolean} can permission check of the signed-in user
 * @returns {string} route path
 */
export function homePath(can) {
  return NAVIGATION_ITEMS.find((item) => can(item.permission))?.to ?? "/login";
}
