import { Badge } from "@/components/ui/Badge";
import { PROJECT_STATUSES } from "@/lib/projectStatus";

/** Status pill of a project: Active, Submitted, Won or Lost (FR-9.6). */
export function ProjectStatusBadge({ status }) {
  const { label, tone } = PROJECT_STATUSES[status];
  return <Badge tone={tone}>{label}</Badge>;
}
