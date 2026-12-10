/** Permission names returned by GET /auth/me; they mirror the backend RBAC table (FR-13.1, SEC-1). */
export const PERMISSIONS = Object.freeze({
  MANAGE_ORGANISATIONS: "manage_organisations",
  MANAGE_USERS: "manage_users",
  VIEW_AUDIT_LOG: "view_audit_log",
  VIEW_PROJECTS: "view_projects",
  CREATE_PROJECT: "create_project",
  VIEW_PROJECT_TIMELINE: "view_project_timeline",
  SET_PROJECT_STATUS: "set_project_status",
  SEARCH_VAULT: "search_vault",
  UPLOAD_RFP: "upload_rfp",
  EDIT_RFP_ANALYSIS: "edit_rfp_analysis",
  MANAGE_CHECKLIST: "manage_checklist",
  MANAGE_COMPLIANCE: "manage_compliance",
  MANAGE_TASKS: "manage_tasks",
});
