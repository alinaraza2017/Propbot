import { Badge } from "@/components/ui/Badge";
import { ROLE_BADGE_TONES, ROLE_LABELS } from "@/lib/roles";

/** Coloured badge naming one of the five roles (FR-13.1). */
export function RoleBadge({ role }) {
  return <Badge tone={ROLE_BADGE_TONES[role]}>{ROLE_LABELS[role]}</Badge>;
}
