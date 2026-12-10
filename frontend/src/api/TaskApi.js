import { ApiClient } from "@/api/ApiClient";

/** Bid task endpoints (Module 17); changes return the project's updated task list. */
export class TaskApi extends ApiClient {
  /** The project's tasks, optionally of one engineer. Implements FR-17.3. */
  forProject(projectId, assigneeId) {
    return this._get(`/projects/${projectId}/tasks`, assigneeId ? { assignee_id: assigneeId } : undefined);
  }

  /** One engineer's tasks across projects; the signed-in user's when no id is given. Implements FR-17.3. */
  forEngineer(assigneeId) {
    return this._get("/tasks", assigneeId ? { assignee_id: assigneeId } : undefined);
  }

  /** Users a task can be assigned to. Implements FR-17.2. */
  assignees() {
    return this._get("/tasks/assignees");
  }

  /** Adds a task by hand. Implements FR-17.2. */
  create(projectId, task) {
    return this._post(`/projects/${projectId}/tasks`, task);
  }

  /** Changes the assignee, due date and status of a task. Implements FR-17.2. */
  update(projectId, taskId, changes) {
    return this._put(`/projects/${projectId}/tasks/${taskId}`, changes);
  }
}
