"""Task entity (Figure 3.22, table tasks)."""

import uuid
from datetime import datetime, timedelta
from types import MappingProxyType
from typing import Final

from sqlalchemy import Boolean, DateTime, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.errors import ConflictError, ValidationFailedError
from app.domain.base import Base
from app.domain.enum_column import EnumColumn
from app.domain.task_status import TaskStatus

# Moves the engineer may make (Figure 3.53); Overdue is set only by the daily check.
_ALLOWED_TRANSITIONS: Final = MappingProxyType(
    {
        TaskStatus.PENDING: frozenset({TaskStatus.IN_PROGRESS}),
        TaskStatus.IN_PROGRESS: frozenset({TaskStatus.COMPLETE}),
        TaskStatus.OVERDUE: frozenset({TaskStatus.COMPLETE}),
        TaskStatus.COMPLETE: frozenset(),
    }
)
_OPEN: Final = frozenset({TaskStatus.PENDING, TaskStatus.IN_PROGRESS, TaskStatus.OVERDUE})


class Task(Base):
    """A bid task with a due date, an optional assignee and a status (Figure 3.53).

    Implements FR-17.1, FR-17.2, FR-17.3, FR-17.4.
    """

    __tablename__ = "tasks"

    task_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("projects.project_id"), nullable=False, index=True)
    checklist_item_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("checklist_items.item_id"), unique=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    assignee_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.user_id"), index=True)
    due_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[TaskStatus] = mapped_column(
        EnumColumn.of(TaskStatus, "task_status_enum"), nullable=False, default=TaskStatus.PENDING
    )
    is_deadline_alerted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    @classmethod
    def create(
        cls,
        project_id: uuid.UUID,
        title: str,
        due_date: datetime,
        checklist_item_id: uuid.UUID | None = None,
    ) -> "Task":
        """A new Pending task, generated from a checklist item or entered by hand. Implements FR-17.1, FR-17.2."""
        name = title.strip()
        if not name:
            raise ValidationFailedError("Task title must not be empty.")
        return cls(
            task_id=uuid.uuid4(),
            project_id=project_id,
            checklist_item_id=checklist_item_id,
            title=name[:255],
            due_date=due_date,
            status=TaskStatus.PENDING,
            is_deadline_alerted=False,
        )

    @property
    def link(self) -> str:
        """Web link of the task's alerts: the project's task list (an alert carries no task text, SEC-12)."""
        return f"/projects/{self.project_id}/tasks"

    @property
    def is_open(self) -> bool:
        """True until the task is complete."""
        return self.status in _OPEN

    def assign_to(self, user_id: uuid.UUID | None) -> uuid.UUID | None:
        """Assign the task to one user (or nobody) and return the previous assignee. Implements FR-17.2."""
        previous = self.assignee_id
        self.assignee_id = user_id
        return previous

    def update_status(self, status: TaskStatus) -> TaskStatus:
        """Move the task along Figure 3.53 and return the previous status. Implements FR-17.2."""
        if status not in _ALLOWED_TRANSITIONS[self.status]:
            raise ConflictError(f"A task cannot move from {self.status.value} to {status.value}.")
        previous = self.status
        self.status = status
        return previous

    def change_due_date(self, due_date: datetime, now: datetime) -> datetime:
        """Set a new due date and return the old one; a later date returns an overdue task to Pending.

        Implements FR-17.2 (Figure 3.53).
        """
        if not self.is_open:
            raise ConflictError("A complete task cannot be rescheduled.")
        previous = self.due_date
        self.due_date = due_date
        # The deadline alert belongs to the old date, so the new date gets its own alert.
        self.is_deadline_alerted = False
        if self.status == TaskStatus.OVERDUE and due_date > now:
            self.status = TaskStatus.PENDING
        return previous

    def is_overdue(self, now: datetime) -> bool:
        """True when the task is not complete and its due date has passed. Implements FR-17.3."""
        return self.is_open and self.due_date < now

    def mark_overdue(self, now: datetime) -> bool:
        """Move an incomplete, past-due task to Overdue; True only on entry (one alert). Implements FR-17.4."""
        if self.status == TaskStatus.OVERDUE or not self.is_overdue(now):
            return False
        self.status = TaskStatus.OVERDUE
        return True

    def mark_deadline_alerted(self, now: datetime, alert_window: timedelta) -> bool:
        """Record the deadline alert of an open task due within `alert_window`; True only the first time.

        Implements FR-17.4.
        """
        is_due_soon = self.is_open and now <= self.due_date <= now + alert_window
        if self.is_deadline_alerted or not is_due_soon:
            return False
        self.is_deadline_alerted = True
        return True
