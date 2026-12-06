import { Badge } from "@/components/ui/Badge";
import { REQUIREMENT_STATUSES } from "@/lib/requirementStatus";

/** Registry status pill (W-09). Implements FR-1.10. */
export function RequirementStatusBadge({ status }) {
  const { label, tone } = REQUIREMENT_STATUSES[status];
  return <Badge tone={tone}>{label}</Badge>;
}
