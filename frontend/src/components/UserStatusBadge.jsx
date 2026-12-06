import { Badge } from "@/components/ui/Badge";

const STATUS_STYLES = Object.freeze({
  active: { tone: "green", label: "Active" },
  pending: { tone: "amber", label: "Invited" },
  deactivated: { tone: "red", label: "Deactivated" },
});

/** Account state of Figure 3.47: Invited (pending activation), Active or Deactivated. */
export function UserStatusBadge({ status }) {
  const { tone, label } = STATUS_STYLES[status];
  return <Badge tone={tone}>{label}</Badge>;
}
