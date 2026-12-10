"""Due date of a generated bid task (FR-17.1, Table 2.55)."""

from datetime import datetime, timedelta


class TaskDueDatePolicy:
    """Computes the due date of a task generated from a checklist item.

    The offset before the closing date comes from configuration (OPS-5). Implements FR-17.1.
    """

    def __init__(self, checklist_item_offset_days: int) -> None:
        """Keep the configured offset of checklist-item tasks (default 14 days)."""
        self._checklist_item_offset = timedelta(days=checklist_item_offset_days)

    def checklist_item_due_date(self, closing_date: datetime, now: datetime) -> datetime:
        """The closing date minus the offset; a date already passed moves to the midpoint between now and closing.

        Implements FR-17.1.
        """
        due_date = closing_date - self._checklist_item_offset
        if due_date < now:
            return now + (closing_date - now) / 2
        return due_date
