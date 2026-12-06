import { GitMerge } from "lucide-react";
import { useCallback, useState } from "react";

import { ErrorState } from "@/components/ErrorState";
import { LoadingState } from "@/components/LoadingState";
import { StatCard } from "@/components/StatCard";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { useAsync } from "@/hooks/useAsync";
import { useAuth } from "@/hooks/useAuth";
import { useProject } from "@/hooks/useProject";
import { useSubmit } from "@/hooks/useSubmit";
import { PERMISSIONS } from "@/lib/permissions";
import { RequirementRow } from "@/pages/rfp/RequirementRow";

const COLUMNS = ["", "ID", "Requirement text", "Category", "Status", "Actions"];

/**
 * W-09 Requirement Registry: counts, merge of selected duplicates and accept / edit / reject of each
 * proposed requirement. Implements FR-1.10.
 */
export function RequirementRegistryPage() {
  const { project } = useProject();
  const { api, can } = useAuth();
  const projectId = project.project_id;
  const { data, error, isLoading, reload, setData } = useAsync(
    useCallback(() => api.requirements.list(projectId), [api, projectId]),
  );
  const [selectedIds, setSelectedIds] = useState([]);
  const change = useSubmit(async (request) => {
    const registry = await request();
    setData(registry);
    return registry;
  });
  const canEdit = can(PERMISSIONS.EDIT_RFP_ANALYSIS);

  if (error) return <ErrorState error={error} onRetry={reload} />;
  if (isLoading && !data) return <LoadingState />;

  const requirements = data;
  const count = (status) => requirements.filter((requirement) => requirement.status === status).length;
  const selected = requirements.filter((requirement) => selectedIds.includes(requirement.requirement_id));

  const toggle = (requirement) =>
    setSelectedIds(
      selectedIds.includes(requirement.requirement_id)
        ? selectedIds.filter((id) => id !== requirement.requirement_id)
        : [...selectedIds, requirement.requirement_id],
    );
  const decide = (requirement, status) =>
    change.submit(() => api.requirements.decide(projectId, requirement.requirement_id, status));
  const edit = (requirement, text) =>
    change.submit(() => api.requirements.edit(projectId, requirement.requirement_id, text));
  const merge = async () => {
    if (await change.submit(() => api.requirements.merge(projectId, selectedIds))) setSelectedIds([]);
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold">Requirement Registry</h2>
        <p className="text-muted-foreground">
          Every extracted requirement gets a unique ID in this project’s registry. Accept, edit, merge or
          reject each one.
        </p>
      </div>
      <div className="grid gap-4 md:grid-cols-4">
        <StatCard label="Total requirements" value={requirements.length} />
        <StatCard label="Accepted" value={count("accepted")} />
        <StatCard label="Needs review" value={count("proposed")} />
        <StatCard label="Rejected" value={count("rejected")} />
      </div>
      {change.error && <Alert tone="error">{change.error}</Alert>}
      {selected.length > 0 && (
        <Alert
          tone="info"
          icon={GitMerge}
          action={
            <Button onClick={merge} disabled={selected.length < 2 || change.isSubmitting}>
              Merge selected
            </Button>
          }
        >
          <strong>{selected.length} selected:</strong>{" "}
          {selected.map((requirement) => requirement.req_code).join(", ")}. The others are merged into the
          lowest ID.
        </Alert>
      )}
      <Card>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b text-left text-xs font-bold uppercase tracking-wider text-muted-foreground">
                {COLUMNS.map((column) => (
                  <th key={column || "select"} scope="col" className="px-5 py-3">
                    {column}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {requirements.length === 0 && (
                <tr>
                  <td colSpan={COLUMNS.length} className="px-5 py-10 text-center text-muted-foreground">
                    No requirements yet. They appear when the RFP has been parsed.
                  </td>
                </tr>
              )}
              {requirements.map((requirement) => (
                <RequirementRow
                  key={requirement.requirement_id}
                  requirement={requirement}
                  isSelected={selectedIds.includes(requirement.requirement_id)}
                  canEdit={canEdit}
                  onToggle={toggle}
                  onDecide={decide}
                  onEdit={edit}
                  isBusy={change.isSubmitting}
                />
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
