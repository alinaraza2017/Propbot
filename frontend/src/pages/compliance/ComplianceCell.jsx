import { Lock } from "lucide-react";

import { ComplianceRatingBadge } from "@/components/ComplianceRatingBadge";
import { ConfidenceBadge } from "@/components/ConfidenceBadge";
import { Button } from "@/components/ui/Button";

/**
 * Rating of one requirement for one model: badge (NC with disqualification-risk label), reason, evidence,
 * review flag and the override action or note. Implements FR-3.5, FR-3.6, FR-3.10.
 */
export function ComplianceCell({ cell, canEdit, onOverride }) {
  if (!cell) return <td className="px-4 py-4 text-muted-foreground">–</td>;
  return (
    <td className={cell.is_disqualification_risk ? "bg-red-50 px-4 py-4 align-top" : "px-4 py-4 align-top"}>
      <div className="space-y-2">
        <div className="flex items-start justify-between gap-2">
          <ComplianceRatingBadge
            rating={cell.rating}
            isDisqualificationRisk={cell.is_disqualification_risk}
          />
          {canEdit && (
            <Button variant="link" size="sm" className="h-auto px-0" onClick={() => onOverride(cell)}>
              Override
            </Button>
          )}
        </div>
        <p className="text-xs">{cell.reason}</p>
        {cell.evidence && <p className="text-xs text-muted-foreground">{cell.evidence}</p>}
        {cell.match_score !== null || cell.needs_review ? (
          <ConfidenceBadge needsReview={cell.needs_review} />
        ) : null}
        {cell.is_overridden && (
          <p className="flex gap-1 text-xs text-violet-800">
            <Lock className="mt-0.5 h-3 w-3 shrink-0" aria-hidden="true" />
            Overridden: {cell.justification}
          </p>
        )}
      </div>
    </td>
  );
}
