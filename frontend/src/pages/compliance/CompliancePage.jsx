import { Download } from "lucide-react";
import { useState } from "react";

import { ErrorState } from "@/components/ErrorState";
import { LoadingState } from "@/components/LoadingState";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { useAuth } from "@/hooks/useAuth";
import { useCompliance } from "@/hooks/useCompliance";
import { useProject } from "@/hooks/useProject";
import { useSubmit } from "@/hooks/useSubmit";
import { saveBlob } from "@/lib/download";
import { PERMISSIONS } from "@/lib/permissions";
import { ComplianceInputsCard } from "@/pages/compliance/ComplianceInputsCard";
import { ComplianceMatrixTable } from "@/pages/compliance/ComplianceMatrixTable";
import { ComplianceScoreCard } from "@/pages/compliance/ComplianceScoreCard";
import { OverrideRatingDialog } from "@/pages/compliance/OverrideRatingDialog";

/**
 * W-14 Compliance Matrix: inputs for up to three models, per-model percentage, the rated matrix with NC
 * disqualification-risk labels, overrides (W-15) and export to Excel. A failed run shows a retry and keeps
 * the saved matrix. Implements FR-3.1, FR-3.3-FR-3.10, REL-5, REL-6.
 */
export function CompliancePage() {
  const { project } = useProject();
  const { api, can } = useAuth();
  const projectId = project.project_id;
  const { matrix, error, isLoading, reload, apply, change, runCheck } = useCompliance(projectId);
  const [overrideTarget, setOverrideTarget] = useState(null);
  const [exported, setExported] = useState(null);
  const exportAction = useSubmit(async () => {
    const file = await api.compliance.export(projectId);
    saveBlob(await api.vault.download(projectId, file.folder, file.file_name), file.file_name);
    setExported(file);
    return file;
  });
  const canEdit = can(PERMISSIONS.MANAGE_COMPLIANCE);

  if (error) return <ErrorState error={error} onRetry={reload} />;
  if (isLoading && !matrix) return <LoadingState />;

  const saveOverride = (cell, rating, justification) =>
    apply((compliance) => compliance.override(projectId, cell.row_id, rating, justification));
  const hasRows = matrix.requirements.length > 0;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold">Compliance Matrix</h2>
        <p className="text-muted-foreground">
          Validate technical specifications against RFP requirements. Compare up to {matrix.max_models} OEM
          models side by side.
        </p>
      </div>
      {runCheck.error && (
        <Alert
          tone="error"
          action={
            runCheck.isRetryable && (
              <Button
                variant="destructive"
                size="sm"
                onClick={runCheck.submit}
                disabled={runCheck.isSubmitting}
              >
                Retry
              </Button>
            )
          }
        >
          {runCheck.error}
          {hasRows && " The last saved matrix is still shown."}
        </Alert>
      )}
      {change.error && <Alert tone="error">{change.error}</Alert>}
      <div className="grid gap-6 xl:grid-cols-[22rem_1fr]">
        <ComplianceInputsCard
          projectId={projectId}
          matrix={matrix}
          canEdit={canEdit}
          change={change}
          runCheck={runCheck}
        />
        <div className="min-w-0 space-y-6">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <p className="text-sm text-muted-foreground">Score = (FC + 0.5 × PC) / total × 100</p>
            {canEdit && (
              <Button
                variant="outline"
                onClick={exportAction.submit}
                disabled={!hasRows || exportAction.isSubmitting}
                title={hasRows ? undefined : "Run the compliance check first"}
              >
                <Download className="mr-2 h-4 w-4" aria-hidden="true" />
                Export to Excel
              </Button>
            )}
          </div>
          {exportAction.error && <Alert tone="error">{exportAction.error}</Alert>}
          {exported && (
            <Alert tone="success">
              Saved as <strong>{exported.file_name}</strong> in /{exported.folder}.
            </Alert>
          )}
          {matrix.models.length > 0 && (
            <div className="grid gap-4 md:grid-cols-2 2xl:grid-cols-3">
              {matrix.models.map((model) => (
                <ComplianceScoreCard key={model.model_id} model={model} />
              ))}
            </div>
          )}
          {hasRows ? (
            <ComplianceMatrixTable
              matrix={matrix}
              canEdit={canEdit}
              onOverride={(requirement, model, cell) => setOverrideTarget({ requirement, model, cell })}
            />
          ) : (
            <Card className="p-10 text-center text-muted-foreground">
              No compliance results yet. Add the proposed models, confirm their specifications and run the
              compliance check.
            </Card>
          )}
        </div>
      </div>
      <OverrideRatingDialog
        target={overrideTarget}
        onClose={() => setOverrideTarget(null)}
        onSave={saveOverride}
      />
    </div>
  );
}
