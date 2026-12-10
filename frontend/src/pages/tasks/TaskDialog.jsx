import { useCallback, useState } from "react";

import { FormField } from "@/components/FormField";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Dialog } from "@/components/ui/Dialog";
import { Input } from "@/components/ui/Input";
import { Select } from "@/components/ui/Select";
import { useAsync } from "@/hooks/useAsync";
import { useAuth } from "@/hooks/useAuth";
import { useSubmit } from "@/hooks/useSubmit";
import { ROLE_LABELS } from "@/lib/roles";
import { NEXT_TASK_STATUSES, TASK_STATUS, toDateTimeInput } from "@/lib/taskStatus";

const UNASSIGNED = "";

function initialForm(task) {
  return task
    ? {
        title: task.title,
        assigneeId: task.assignee_id ?? UNASSIGNED,
        dueDate: toDateTimeInput(task.due_date),
        status: task.status,
      }
    : { title: "", assigneeId: UNASSIGNED, dueDate: "", status: "pending" };
}

/**
 * W-45 Assign / Edit Task: adds a task by hand, or changes the assignee, due date and status of a task.
 * Every change is audited on the server (FR-17.5). Implements FR-17.2.
 * @param {{ open: boolean, onOpenChange: Function, project: object, task: object|null, onSaved: Function }} props
 */
export function TaskDialog({ open, onOpenChange, project, task, onSaved }) {
  const { api } = useAuth();
  const [form, setForm] = useState(() => initialForm(task));
  const assignees = useAsync(useCallback(() => api.tasks.assignees(), [api]));
  const { submit, isSubmitting, error, clearError } = useSubmit((request) => request());
  const isEdit = Boolean(task);
  const statusChoices = isEdit ? [task.status, ...NEXT_TASK_STATUSES[task.status]] : [];

  const update = (field) => (event) => setForm({ ...form, [field]: event.target.value });

  const close = (isOpen) => {
    if (!isOpen) clearError();
    onOpenChange(isOpen);
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    const assigneeId = form.assigneeId || null;
    // The browser's local date and time are sent with their offset, so the server stores the exact moment.
    const dueDate = new Date(form.dueDate).toISOString();
    const tasks = await submit(() =>
      isEdit
        ? api.tasks.update(project.project_id, task.task_id, {
            assignee_id: assigneeId,
            due_date: dueDate,
            status: form.status,
          })
        : api.tasks.create(project.project_id, {
            title: form.title.trim(),
            due_date: dueDate,
            assignee_id: assigneeId,
          }),
    );
    if (tasks) {
      onSaved(tasks);
      close(false);
    }
  };

  return (
    <Dialog
      open={open}
      onOpenChange={close}
      title={isEdit ? "Assign / Edit Task" : "Add Task"}
      description={`Bid task of ${project.name}. The assignee is notified in PropBot.`}
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        {(error || assignees.error) && <Alert tone="error">{error ?? assignees.error.message}</Alert>}
        <FormField id="task-title" label="Task">
          <Input
            id="task-title"
            value={form.title}
            onChange={update("title")}
            maxLength={255}
            required
            disabled={isEdit}
          />
        </FormField>
        <FormField id="task-assignee" label="Assignee">
          <Select id="task-assignee" value={form.assigneeId} onChange={update("assigneeId")}>
            <option value={UNASSIGNED}>Unassigned</option>
            {(assignees.data ?? []).map((person) => (
              <option key={person.user_id} value={person.user_id}>
                {person.name} ({ROLE_LABELS[person.role]})
              </option>
            ))}
          </Select>
        </FormField>
        <div className="grid gap-4 sm:grid-cols-2">
          <FormField id="task-due-date" label="Due date">
            <Input
              id="task-due-date"
              type="datetime-local"
              value={form.dueDate}
              onChange={update("dueDate")}
              required
            />
          </FormField>
          {isEdit && (
            <FormField id="task-status" label="Status">
              <Select id="task-status" value={form.status} onChange={update("status")}>
                {statusChoices.map((status) => (
                  <option key={status} value={status}>
                    {TASK_STATUS[status].label}
                  </option>
                ))}
              </Select>
            </FormField>
          )}
        </div>
        {isEdit && task.status === "overdue" && (
          <Alert tone="warning">A later due date returns this overdue task to Pending.</Alert>
        )}
        <div className="flex justify-end gap-3">
          <Button type="button" variant="outline" onClick={() => close(false)}>
            Cancel
          </Button>
          <Button type="submit" disabled={isSubmitting}>
            {isEdit ? "Save Changes" : "Add Task"}
          </Button>
        </div>
      </form>
    </Dialog>
  );
}
