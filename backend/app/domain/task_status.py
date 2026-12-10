"""Bid task states (Figure 3.53)."""

from enum import StrEnum


class TaskStatus(StrEnum):
    """The four states of a bid task. Implements FR-17.2, FR-17.3."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETE = "complete"
    OVERDUE = "overdue"
