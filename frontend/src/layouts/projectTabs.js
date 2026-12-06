import { PERMISSIONS } from "@/lib/permissions";

/** Tabs of a project and the permission each needs (relative router paths). */
export const PROJECT_TABS = Object.freeze([
  { path: "vault", label: "Vault", permission: PERMISSIONS.VIEW_PROJECTS },
  { path: "timeline", label: "Timeline", permission: PERMISSIONS.VIEW_PROJECT_TIMELINE },
]);
