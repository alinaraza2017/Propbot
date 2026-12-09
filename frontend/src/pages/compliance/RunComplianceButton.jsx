import { Zap } from "lucide-react";

import { Button } from "@/components/ui/Button";
import { runBlocker } from "@/lib/complianceReadiness";

/**
 * "Run Compliance Check" with the reason shown when it is disabled (Section 2.8.1).
 * Implements FR-3.2, FR-3.3.
 */
export function RunComplianceButton({ matrix, isBusy, onRun, className }) {
  const blocker = runBlocker(matrix);
  return (
    <div className={className}>
      <Button className="w-full" onClick={onRun} disabled={Boolean(blocker) || isBusy}>
        <Zap className="mr-2 h-4 w-4" aria-hidden="true" />
        {isBusy ? "Running compliance check…" : "Run Compliance Check"}
      </Button>
      {blocker && <p className="mt-2 text-xs text-muted-foreground">{blocker}</p>}
    </div>
  );
}
