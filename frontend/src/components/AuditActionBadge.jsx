import { Badge } from "@/components/ui/Badge";

const ACTION_TONES = Object.freeze({
  COMPLIANCE_MATRIX_CREATION: "violet",
  COMPLIANCE_OVERRIDE: "violet",
  CHECKLIST_GENERATION: "violet",
  DOCUMENT_EXPORT: "blue",
  USER_DEACTIVATION: "red",
  ACCOUNT_LOCKED: "red",
  UPLOAD_REJECTED: "red",
  AI_BUDGET_WARNING: "amber",
  REQUIREMENT_DECISION: "green",
  SPECIFICATION_CONFIRMED: "green",
  TASK_CREATION: "blue",
  TASK_ASSIGNMENT: "blue",
  TASK_STATUS_CHANGE: "green",
  TASK_DUE_DATE_CHANGE: "amber",
});

/** Action type pill of the audit log and project timeline (W-41, W-42). */
export function AuditActionBadge({ actionType }) {
  return <Badge tone={ACTION_TONES[actionType] ?? "gray"}>{actionType}</Badge>;
}
