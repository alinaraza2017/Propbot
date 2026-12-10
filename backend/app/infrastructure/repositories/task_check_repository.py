"""Platform-level reading of open tasks for the daily deadline check (FR-17.4)."""

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.project import Project
from app.domain.task import Task
from app.domain.task_status import TaskStatus


class TaskCheckRepository:
    """Finds open tasks of every organisation that are due before a given time.

    The daily check runs outside any user request, so it is not organisation-scoped
    (like ParseRecoveryRepository); each alert goes only to the task's own assignee.
    Implements FR-17.4.
    """

    def __init__(self, session: Session) -> None:
        """Bind the repository to a session."""
        self._session = session

    def open_tasks_due_before(self, latest_due_date: datetime) -> list[tuple[Task, Project]]:
        """(task, project) of every task that is not complete and is due before `latest_due_date`."""
        statement = (
            select(Task, Project)
            .join(Project, Project.project_id == Task.project_id)
            .where(Task.status != TaskStatus.COMPLETE, Task.due_date <= latest_due_date)
            .order_by(Task.due_date)
        )
        return list(self._session.execute(statement).tuples())
