"""One bid task (W-44)."""

import uuid
from datetime import datetime

from pydantic import BaseModel

from app.domain.task import Task
from app.domain.task_status import TaskStatus


class TaskResponse(BaseModel):
    """Title, project, assignee, due date, status and the overdue highlight. Implements FR-17.1-FR-17.3."""

    task_id: uuid.UUID
    project_id: uuid.UUID
    project_name: str
    title: str
    is_generated: bool
    assignee_id: uuid.UUID | None
    assignee_name: str | None
    due_date: datetime
    status: TaskStatus
    is_overdue: bool

    @classmethod
    def of(cls, row: tuple[Task, str, str | None], now: datetime) -> "TaskResponse":
        """Build the response; a past-due open task is highlighted even before the daily check ran."""
        task, project_name, assignee_name = row
        return cls(
            task_id=task.task_id,
            project_id=task.project_id,
            project_name=project_name,
            title=task.title,
            is_generated=task.checklist_item_id is not None,
            assignee_id=task.assignee_id,
            assignee_name=assignee_name,
            due_date=task.due_date,
            status=task.status,
            is_overdue=task.is_overdue(now),
        )
