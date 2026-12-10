import { Badge } from "@/components/ui/Badge";
import { TASK_STATUS } from "@/lib/taskStatus";

/** Status pill of a bid task; a past-due open task shows as Overdue in red (FR-17.3). */
export function TaskStatusBadge({ task }) {
  const status = task.is_overdue && task.status !== "complete" ? "overdue" : task.status;
  return <Badge tone={TASK_STATUS[status].tone}>{TASK_STATUS[status].label}</Badge>;
}
