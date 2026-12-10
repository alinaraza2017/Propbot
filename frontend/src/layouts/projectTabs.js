import { PERMISSIONS } from "@/lib/permissions";

/** Tabs of a project and the permission each needs (relative router paths). */
export const PROJECT_TABS = Object.freeze([
  { path: "rfp", label: "RFP Analysis", permission: PERMISSIONS.VIEW_PROJECTS },
  { path: "requirements", label: "Requirements", permission: PERMISSIONS.VIEW_PROJECTS },
  { path: "checklist", label: "Checklist", permission: PERMISSIONS.VIEW_PROJECTS },
  { path: "compliance", label: "Compliance", permission: PERMISSIONS.VIEW_PROJECTS },
  { path: "tasks", label: "Tasks", permission: PERMISSIONS.VIEW_PROJECTS },
  { path: "vault", label: "Vault", permission: PERMISSIONS.VIEW_PROJECTS },
  { path: "timeline", label: "Timeline", permission: PERMISSIONS.VIEW_PROJECT_TIMELINE },
]);
