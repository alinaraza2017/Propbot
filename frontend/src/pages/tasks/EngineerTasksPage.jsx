import { useCallback, useState } from "react";

import { ErrorState } from "@/components/ErrorState";
import { LoadingState } from "@/components/LoadingState";
import { PageHeader } from "@/components/PageHeader";
import { Card } from "@/components/ui/Card";
import { Select } from "@/components/ui/Select";
import { useAsync } from "@/hooks/useAsync";
import { useAuth } from "@/hooks/useAuth";
import { TaskTable } from "@/pages/tasks/TaskTable";

/**
 * Tasks of one engineer across all projects (W-44 per-engineer view): the signed-in user's own
 * tasks by default, or another engineer's. Overdue tasks are highlighted. Implements FR-17.3.
 */
export function EngineerTasksPage() {
  const { api, user } = useAuth();
  const [assigneeId, setAssigneeId] = useState(user.user_id);
  const people = useAsync(useCallback(() => api.tasks.assignees(), [api]));
  const { data, error, isLoading, reload } = useAsync(
    useCallback(() => api.tasks.forEngineer(assigneeId), [api, assigneeId]),
  );

  if (error) return <ErrorState error={error} onRetry={reload} />;

  return (
    <div>
      <PageHeader
        breadcrumb={["Workspace", "Tasks"]}
        title="Bid Tasks & Deadlines"
        subtitle="Tasks per engineer across all projects, earliest due date first."
        actions={
          <Select
            aria-label="Engineer"
            className="h-10 w-56"
            value={assigneeId}
            onChange={(event) => setAssigneeId(event.target.value)}
          >
            <option value={user.user_id}>My tasks</option>
            {(people.data ?? [])
              .filter((person) => person.user_id !== user.user_id)
              .map((person) => (
                <option key={person.user_id} value={person.user_id}>
                  {person.name}
                </option>
              ))}
          </Select>
        }
      />
      <Card>
        {isLoading && !data ? (
          <LoadingState />
        ) : (
          <TaskTable tasks={data} showProject emptyText="No tasks are assigned to this engineer." />
        )}
      </Card>
    </div>
  );
}
