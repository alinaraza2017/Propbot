import { Card } from "@/components/ui/Card";

/** "X of Y documents collected" bar with the percentage complete (W-11). Implements FR-2.5. */
export function SubmissionProgressCard({ collectedCount, totalCount }) {
  const percentage = totalCount === 0 ? 0 : Math.round((collectedCount / totalCount) * 100);
  return (
    <Card className="space-y-4 p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <h3 className="text-lg font-bold">Submission Progress</h3>
          <span className="rounded-full bg-muted px-3 py-1 text-xs font-semibold">
            {collectedCount} of {totalCount} documents collected
          </span>
        </div>
        <p className="font-bold">{percentage}% Complete</p>
      </div>
      <div
        className="h-2 w-full overflow-hidden rounded-full bg-muted"
        role="progressbar"
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={percentage}
        aria-label="Submission progress"
      >
        <div className="h-full rounded-full bg-primary transition-all" style={{ width: `${percentage}%` }} />
      </div>
    </Card>
  );
}
