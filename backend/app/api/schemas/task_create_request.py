"""Body of "Add Task" (W-45)."""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class TaskCreateRequest(BaseModel):
    """Title, due date (local tender time when no time zone is given) and optional assignee. Implements FR-17.2."""

    title: str = Field(min_length=1, max_length=255)
    due_date: datetime
    assignee_id: uuid.UUID | None = None
