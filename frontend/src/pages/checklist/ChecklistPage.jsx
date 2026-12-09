import { ListChecks, Plus } from "lucide-react";
import { useCallback, useState } from "react";

import { ErrorState } from "@/components/ErrorState";
import { LoadingState } from "@/components/LoadingState";
import { SubmissionProgressCard } from "@/components/SubmissionProgressCard";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Select } from "@/components/ui/Select";
import { useAsync } from "@/hooks/useAsync";
import { useAuth } from "@/hooks/useAuth";
import { useProject } from "@/hooks/useProject";
import { useSubmit } from "@/hooks/useSubmit";
import { saveBlob } from "@/lib/download";
import { PERMISSIONS } from "@/lib/permissions";
import { TEAM_LABELS } from "@/lib/teams";
import { AddCustomItemDialog } from "@/pages/checklist/AddCustomItemDialog";
import { ChecklistItemRow } from "@/pages/checklist/ChecklistItemRow";

const COLUMNS = ["Document name", "Type", "Responsible team", "Status", "Action"];
const ALL = "all";
const DRAFTS_FOLDER = "Drafts";
const STATUS_FILTERS = Object.freeze({
  [ALL]: { label: "All statuses", matches: () => true },
  missing: { label: "Missing", matches: (item) => !item.is_collected },
  collected: { label: "Collected", matches: (item) => item.is_collected },
});

/**
 * W-11 Submission Checklist: generation from the parsed RFP, live progress, one-click tick-off with an
 * optional file, type changes, custom items and the list of missing mandatory documents.
 * Implements FR-2.1-FR-2.5, FR-2.7.
 */
export function ChecklistPage() {
  const { project } = useProject();
  const { api, can } = useAuth();
  const projectId = project.project_id;
  const { data, error, isLoading, reload, setData } = useAsync(
    useCallback(() => api.checklist.get(projectId), [api, projectId]),
  );
  const [statusFilter, setStatusFilter] = useState(ALL);
  const [teamFilter, setTeamFilter] = useState(ALL);
  const [isAddOpen, setIsAddOpen] = useState(false);
  const change = useSubmit(async (request) => {
    const checklist = await request();
    setData(checklist);
    return checklist;
  });
  const canEdit = can(PERMISSIONS.MANAGE_CHECKLIST);

  if (error) return <ErrorState error={error} onRetry={reload} />;
  if (isLoading && !data) return <LoadingState />;

  const generate = () => change.submit(() => api.checklist.generate(projectId));
  const setMandatory = (item, isMandatory) =>
    change.submit(() => api.checklist.setMandatory(projectId, item.item_id, isMandatory));
  const collect = (item, file) => change.submit(() => api.checklist.collect(projectId, item.item_id, file));
  const openFile = (item) =>
    change.submit(async () => {
      saveBlob(await api.vault.download(projectId, DRAFTS_FOLDER, item.file_name), item.file_name);
      return data;
    });

  const shownItems = data.items.filter(
    (item) =>
      STATUS_FILTERS[statusFilter].matches(item) &&
      (teamFilter === ALL || item.responsible_team === teamFilter),
  );
  const totalCount = data.items.length;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold">Submission Checklist</h2>
        <p className="text-muted-foreground">
          Complete the mandatory documentation to finalize your proposal submission.
        </p>
      </div>
      <SubmissionProgressCard collectedCount={data.collected_count} totalCount={totalCount} />
      {change.error && (
        <Alert
          tone="error"
          action={
            totalCount === 0 &&
            change.isRetryable && (
              <Button variant="destructive" size="sm" onClick={generate} disabled={change.isSubmitting}>
                Retry
              </Button>
            )
          }
        >
          {change.error}
        </Alert>
      )}
      <Card>
        <div className="flex flex-wrap items-center justify-between gap-3 p-5">
          <h3 className="text-lg font-bold">Documentation Checklist</h3>
          <div className="flex flex-wrap gap-2">
            <Select
              aria-label="Filter by status"
              className="h-10 w-40"
              value={statusFilter}
              onChange={(event) => setStatusFilter(event.target.value)}
            >
              {Object.entries(STATUS_FILTERS).map(([value, filter]) => (
                <option key={value} value={value}>
                  {filter.label}
                </option>
              ))}
            </Select>
            <Select
              aria-label="Filter by team"
              className="h-10 w-40"
              value={teamFilter}
              onChange={(event) => setTeamFilter(event.target.value)}
            >
              <option value={ALL}>All teams</option>
              {Object.entries(TEAM_LABELS).map(([team, label]) => (
                <option key={team} value={team}>
                  {label}
                </option>
              ))}
            </Select>
            {canEdit && totalCount === 0 && (
              <Button onClick={generate} disabled={change.isSubmitting}>
                <ListChecks className="mr-2 h-4 w-4" aria-hidden="true" />
                {change.isSubmitting ? "Generating…" : "Generate Checklist"}
              </Button>
            )}
            {canEdit && (
              <Button variant="outline" onClick={() => setIsAddOpen(true)}>
                <Plus className="mr-2 h-4 w-4" aria-hidden="true" />
                Add Custom Item
              </Button>
            )}
          </div>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-y text-left text-xs font-bold uppercase tracking-wider text-muted-foreground">
                {COLUMNS.map((column) => (
                  <th
                    key={column}
                    scope="col"
                    className={column === "Action" ? "px-5 py-3 text-right" : "px-5 py-3"}
                  >
                    {column}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {shownItems.length === 0 && (
                <tr>
                  <td colSpan={COLUMNS.length} className="px-5 py-10 text-center text-muted-foreground">
                    {totalCount === 0
                      ? "No checklist yet. Generate it once the RFP has been parsed."
                      : "No items match the filters."}
                  </td>
                </tr>
              )}
              {shownItems.map((item) => (
                <ChecklistItemRow
                  key={item.item_id}
                  item={item}
                  canEdit={canEdit}
                  isBusy={change.isSubmitting}
                  onSetMandatory={setMandatory}
                  onCollect={collect}
                  onOpenFile={openFile}
                />
              ))}
            </tbody>
          </table>
        </div>
      </Card>
      {data.missing_mandatory.length > 0 && (
        <Alert tone="warning">
          <strong>Missing mandatory documents ({data.missing_mandatory.length}):</strong>{" "}
          {data.missing_mandatory.join(", ")}.
        </Alert>
      )}
      {canEdit && (
        <AddCustomItemDialog
          open={isAddOpen}
          onOpenChange={setIsAddOpen}
          project={project}
          onAdded={setData}
        />
      )}
    </div>
  );
}
