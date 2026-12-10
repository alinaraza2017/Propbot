"""Daily task check: overdue tasks and deadline alerts (Figure 3.14, Figure 3.39 control lifeline)."""

import logging
from datetime import timedelta

from sqlalchemy.orm import Session

from app.core.clock import Clock
from app.domain.audit_action import AuditAction
from app.domain.notification import Notification
from app.domain.notification_event import NotificationEvent
from app.domain.task import Task
from app.domain.task_status import TaskStatus
from app.infrastructure.database import Database
from app.infrastructure.repositories.task_check_repository import TaskCheckRepository
from app.services.audit_service import AuditService

_logger = logging.getLogger(__name__)


class TaskDeadlineCheck:
    """Marks incomplete past-due tasks Overdue and sends the in-app deadline and overdue alerts.

    It runs once a day for all organisations (DailyJobRunner) and opens its own session. A task
    alerts only once per state: on entering Overdue, and once when it comes within the
    configured window of its due date. Implements FR-17.3, FR-17.4, FR-17.5.
    """

    def __init__(self, database: Database, clock: Clock, deadline_alert_window: timedelta) -> None:
        """Keep the database, the clock and the configured deadline-alert window (OPS-5)."""
        self._database = database
        self._clock = clock
        self._window = deadline_alert_window

    def run(self) -> tuple[int, int]:
        """Check every open task due before the end of the alert window; return (overdue, due-soon) counts.

        Implements FR-17.4.
        """
        now = self._clock.now()
        overdue_count = due_soon_count = 0
        with self._database.session() as session:
            audit = AuditService(session)
            for task, project in TaskCheckRepository(session).open_tasks_due_before(now + self._window):
                if task.mark_overdue(now):
                    overdue_count += 1
                    audit.record_system(
                        AuditAction.TASK_STATUS_CHANGE,
                        {"task": task.title, "to": TaskStatus.OVERDUE.value},
                        project,
                    )
                    self._alert(session, task, NotificationEvent.TASK_OVERDUE)
                elif task.mark_deadline_alerted(now, self._window):
                    due_soon_count += 1
                    self._alert(session, task, NotificationEvent.TASK_DUE_SOON)
            session.commit()
        _logger.info("task check finished", extra={"overdue": overdue_count, "due_soon": due_soon_count})
        return overdue_count, due_soon_count

    @staticmethod
    def _alert(session: Session, task: Task, event: NotificationEvent) -> None:
        # Unassigned tasks are highlighted in the task views but alert nobody (decision I85).
        if task.assignee_id is not None:
            session.add(Notification.send(task.assignee_id, task.project_id, event, task.link))
