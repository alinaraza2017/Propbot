import { Pencil } from "lucide-react";

import { TaskStatusBadge } from "@/components/TaskStatusBadge";
import { Button } from "@/components/ui/Button";
import { cn } from "@/lib/cn";
import { formatDateTime } from "@/lib/format";

/**
 * Task list of W-44; overdue rows are highlighted in red (FR-17.3).
 * @param {{ tasks: object[], showProject: boolean, onEdit?: (task: object) => void, emptyText: string }} props
 */
export function TaskTable({ tasks, showProject, onEdit, emptyText }) {
  const columns = ["Task", ...(showProject ? ["Project"] : []), "Source", "Assignee", "Due date", "Status"];
  if (onEdit) columns.push("Action");
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-y text-left text-xs font-bold uppercase tracking-wider text-muted-foreground">
            {columns.map((column) => (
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
          {tasks.length === 0 && (
            <tr>
              <td colSpan={columns.length} className="px-5 py-10 text-center text-muted-foreground">
                {emptyText}
              </td>
            </tr>
          )}
          {tasks.map((task) => (
            <tr
              key={task.task_id}
              className={cn("border-b last:border-0", task.is_overdue && "bg-red-50")}
              data-overdue={task.is_overdue}
            >
              <td className="px-5 py-3 font-medium">{task.title}</td>
              {showProject && <td className="px-5 py-3">{task.project_name}</td>}
              <td className="px-5 py-3 text-muted-foreground">
                {task.is_generated ? "Checklist item" : "Manual"}
              </td>
              <td className="px-5 py-3">
                {task.assignee_name ?? <span className="text-muted-foreground">Unassigned</span>}
              </td>
              <td className={cn("px-5 py-3", task.is_overdue && "font-semibold text-red-700")}>
                {formatDateTime(task.due_date)}
              </td>
              <td className="px-5 py-3">
                <TaskStatusBadge task={task} />
              </td>
              {onEdit && (
                <td className="px-5 py-3 text-right">
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => onEdit(task)}
                    aria-label={`Edit ${task.title}`}
                  >
                    <Pencil className="mr-1 h-4 w-4" aria-hidden="true" /> Edit
                  </Button>
                </td>
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
