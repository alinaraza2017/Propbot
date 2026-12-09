import { AlertCircle } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { ErrorState } from "@/components/ErrorState";
import { LoadingState } from "@/components/LoadingState";
import { Alert } from "@/components/ui/Alert";
import { Card } from "@/components/ui/Card";
import { useAuth } from "@/hooks/useAuth";
import { useCompliance } from "@/hooks/useCompliance";
import { useProject } from "@/hooks/useProject";
import { modelName } from "@/lib/complianceReadiness";
import { PERMISSIONS } from "@/lib/permissions";
import { EditParameterDialog } from "@/pages/compliance/EditParameterDialog";
import { RunComplianceButton } from "@/pages/compliance/RunComplianceButton";
import { SpecificationCard } from "@/pages/compliance/SpecificationCard";

/**
 * W-13 Specification Retrieval: the parameter table of each proposed model, from the internal database or
 * extracted from an uploaded datasheet and confirmed by the engineer; the run stays disabled until every
 * extracted parameter is confirmed. Implements FR-3.2.
 */
export function SpecificationPage() {
  const { project } = useProject();
  const { can } = useAuth();
  const navigate = useNavigate();
  const projectId = project.project_id;
  const { matrix, error, isLoading, reload, apply, change, runCheck } = useCompliance(projectId);
  const [editTarget, setEditTarget] = useState(null);
  const canEdit = can(PERMISSIONS.MANAGE_COMPLIANCE);

  if (error) return <ErrorState error={error} onRetry={reload} />;
  if (isLoading && !matrix) return <LoadingState />;

  const upload = (model, file) =>
    change.submit((api) => api.uploadDatasheet(projectId, model.model_id, file));
  const confirm = (model, keys) => change.submit((api) => api.confirm(projectId, model.model_id, keys));
  const saveValue = (parameter, value, unit) =>
    apply((api) => api.updateParameter(projectId, editTarget.model.model_id, parameter.key, value, unit));
  const run = async () => {
    if (await runCheck.submit()) navigate("..", { relative: "path" });
  };
  const unconfirmed = matrix.models.filter((model) => !model.spec_confirmed);

  return (
    <div className="space-y-6">
      <div>
        <p className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
          <Link to=".." relative="path" className="hover:underline">
            Compliance Matrix
          </Link>{" "}
          / Specifications
        </p>
        <h2 className="text-2xl font-bold">Specification Retrieval</h2>
        <p className="text-muted-foreground">
          Each proposed model needs a structured parameter table before the compliance check can run.
        </p>
      </div>
      {change.error && <Alert tone="error">{change.error}</Alert>}
      {runCheck.error && <Alert tone="error">{runCheck.error}</Alert>}
      {matrix.models.length === 0 ? (
        <Card className="p-10 text-center text-muted-foreground">
          No proposed model yet. Add models on the{" "}
          <Link to=".." relative="path" className="font-medium text-brand hover:underline">
            Compliance Matrix
          </Link>{" "}
          page.
        </Card>
      ) : (
        <div className="grid gap-6 xl:grid-cols-2">
          {matrix.models.map((model) => (
            <SpecificationCard
              key={model.model_id}
              model={model}
              canEdit={canEdit}
              isBusy={change.isSubmitting}
              onUpload={upload}
              onConfirm={confirm}
              onEdit={(owner, parameter) => setEditTarget({ model: owner, parameter })}
            />
          ))}
        </div>
      )}
      {unconfirmed.length > 0 ? (
        <Alert
          tone="warning"
          icon={AlertCircle}
          action={
            canEdit && <RunComplianceButton matrix={matrix} isBusy={runCheck.isSubmitting} onRun={run} />
          }
        >
          <strong>Confirmation required for {unconfirmed.map(modelName).join(", ")}.</strong> The compliance
          check stays disabled until every extracted parameter is confirmed.
        </Alert>
      ) : (
        canEdit &&
        matrix.models.length > 0 && (
          <RunComplianceButton
            className="ml-auto max-w-xs"
            matrix={matrix}
            isBusy={runCheck.isSubmitting}
            onRun={run}
          />
        )
      )}
      <EditParameterDialog
        parameter={editTarget?.parameter ?? null}
        onClose={() => setEditTarget(null)}
        onSave={saveValue}
      />
    </div>
  );
}
