"""Body of "Edit Task" (W-45)."""

import uuid
from datetime import datetime

from pydantic import BaseModel

from app.domain.task_status import TaskStatus


class TaskUpdateRequest(BaseModel):
    """The task's assignee (none to unassign), due date and status as shown in W-45. Implements FR-17.2."""

    assignee_id: uuid.UUID | None
    due_date: datetime
    status: TaskStatus
