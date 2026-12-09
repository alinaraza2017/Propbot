import { Card } from "@/components/ui/Card";
import { modelName } from "@/lib/complianceReadiness";

const RING_RADIUS = 34;
const RING_LENGTH = 2 * Math.PI * RING_RADIUS;

/**
 * Overall compliance percentage of one model with its NC and needs-review counts (W-14).
 * Implements FR-3.4, FR-3.5, FR-3.10.
 */
export function ComplianceScoreCard({ model }) {
  const percentage = model.percentage ?? 0;
  return (
    <Card className="flex items-center gap-4 p-5">
      <svg
        viewBox="0 0 80 80"
        className="h-20 w-20 shrink-0"
        role="img"
        aria-label={`${percentage}% compliant`}
      >
        <circle cx="40" cy="40" r={RING_RADIUS} className="fill-none stroke-muted" strokeWidth="8" />
        <circle
          cx="40"
          cy="40"
          r={RING_RADIUS}
          className="fill-none stroke-primary"
          strokeWidth="8"
          strokeDasharray={RING_LENGTH}
          strokeDashoffset={RING_LENGTH * (1 - percentage / 100)}
          transform="rotate(-90 40 40)"
        />
        <text x="40" y="45" textAnchor="middle" className="fill-current text-[14px] font-bold">
          {model.percentage === null ? "–" : `${percentage}%`}
        </text>
      </svg>
      <div>
        <p className="font-bold">{modelName(model)}</p>
        <p className="text-sm text-muted-foreground">
          {model.percentage === null ? "Not rated yet" : `${percentage}% compliant`}
        </p>
        {model.nc_count > 0 && (
          <p className="text-sm font-semibold text-red-700">
            {model.nc_count} NC {model.nc_count === 1 ? "item requires" : "items require"} attention before
            submission
          </p>
        )}
        {model.needs_review_count > 0 && (
          <p className="text-sm text-amber-700">{model.needs_review_count} rows need review</p>
        )}
      </div>
    </Card>
  );
}
