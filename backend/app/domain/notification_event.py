"""Event types of in-app alerts (Figure 3.21)."""

from enum import StrEnum


class NotificationEvent(StrEnum):
    """Task events that produce an in-app alert. Implements FR-17.4."""

    TASK_ASSIGNED = "task_assigned"
    TASK_DUE_SOON = "task_due_soon"
    TASK_OVERDUE = "task_overdue"
