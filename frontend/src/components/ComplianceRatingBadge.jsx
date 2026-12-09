import { Badge } from "@/components/ui/Badge";
import { RATINGS } from "@/lib/complianceRatings";

/**
 * FC / PC / NC pill with its full name for screen readers; NC adds the red "Disqualification risk" label.
 * Implements FR-3.5, USE-2, USE-5.
 */
export function ComplianceRatingBadge({ rating, isDisqualificationRisk = false }) {
  const { label, tone } = RATINGS[rating];
  return (
    <span className="inline-flex flex-col items-start gap-1">
      <Badge tone={tone} title={label}>
        {rating}
        <span className="sr-only"> – {label}</span>
      </Badge>
      {isDisqualificationRisk && (
        <span className="text-xs font-bold uppercase tracking-wide text-red-700">Disqualification risk</span>
      )}
    </span>
  );
}
