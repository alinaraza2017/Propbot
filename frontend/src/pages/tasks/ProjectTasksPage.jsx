import { Plus } from "lucide-react";
import { useCallback, useState } from "react";

import { ErrorState } from "@/components/ErrorState";
import { LoadingState } from "@/components/LoadingState";
import { StatCard } from "@/components/StatCard";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Select } from "@/components/ui/Select";
import { useAsync } from "@/hooks/useAsync";
import { useAuth } from "@/hooks/useAuth";
import { useProject } from "@/hooks/useProject";
import { PERMISSIONS } from "@/lib/permissions";
import { TaskDialog } from "@/pages/tasks/TaskDialog";
import { TaskTable } from "@/pages/tasks/TaskTable";

const ALL = "";

/**
 * W-44 Bid Tasks & Deadlines of one project: tasks generated from the checklist and added by hand,
 * filter per engineer, overdue tasks highlighted, add and edit (W-45). Implements FR-17.1-FR-17.3.
 */
export function ProjectTasksPage() {
  const { project } = useProject();
  const { api, can } = useAuth();
  const projectId = project.project_id;
  const [assigneeFilter, setAssigneeFilter] = useState(ALL);
  const { data, error, isLoading, reload, setData } = useAsync(
    useCallback(() => api.tasks.forProject(projectId), [api, projectId]),
  );
  const [editing, setEditing] = useState({ isOpen: false, task: null });
  const canEdit = can(PERMISSIONS.MANAGE_TASKS);

  if (error) return <ErrorState error={error} onRetry={reload} />;
  if (isLoading && !data) return <LoadingState />;

  const assignees = [
    ...new Map(data.filter((task) => task.assignee_id).map((task) => [task.assignee_id, task.assignee_name])),
  ];
  const shown = data.filter((task) => assigneeFilter === ALL || task.assignee_id === assigneeFilter);
  const overdueCount = data.filter((task) => task.is_overdue).length;
  const completeCount = data.filter((task) => task.status === "complete").length;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold">Bid Tasks &amp; Deadlines</h2>
        <p className="text-muted-foreground">
          Tasks are created from the checklist once the closing date is confirmed; add your own and assign
          them.
        </p>
      </div>
      <div className="grid gap-4 sm:grid-cols-3">
        <StatCard label="Tasks" value={data.length} />
        <StatCard label="Complete" value={completeCount} />
        <StatCard label="Overdue" value={overdueCount} />
      </div>
      {!project.closing_date && (
        <Alert tone="warning">
          Checklist tasks are created when the bid closing date is confirmed on the RFP Analysis tab.
        </Alert>
      )}
      <Card>
        <div className="flex flex-wrap items-center justify-between gap-3 p-5">
          <h3 className="text-lg font-bold">Task List</h3>
          <div className="flex flex-wrap gap-2">
            <Select
              aria-label="Filter by engineer"
              className="h-10 w-48"
              value={assigneeFilter}
              onChange={(event) => setAssigneeFilter(event.target.value)}
            >
              <option value={ALL}>All engineers</option>
              {assignees.map(([assigneeId, name]) => (
                <option key={assigneeId} value={assigneeId}>
                  {name}
                </option>
              ))}
            </Select>
            {canEdit && (
              <Button onClick={() => setEditing({ isOpen: true, task: null })}>
                <Plus className="mr-2 h-4 w-4" aria-hidden="true" /> Add Task
              </Button>
            )}
          </div>
        </div>
        <TaskTable
          tasks={shown}
          showProject={false}
          onEdit={canEdit ? (task) => setEditing({ isOpen: true, task }) : undefined}
          emptyText={data.length === 0 ? "No tasks yet." : "No tasks match the filter."}
        />
      </Card>
      {canEdit && editing.isOpen && (
        <TaskDialog
          open={editing.isOpen}
          onOpenChange={(isOpen) => setEditing({ isOpen, task: isOpen ? editing.task : null })}
          project={project}
          task={editing.task}
          onSaved={setData}
        />
      )}
    </div>
  );
}
