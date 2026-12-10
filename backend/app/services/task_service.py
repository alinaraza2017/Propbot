"""Bid task views, manual tasks, assignment, due dates and status (Figure 3.14, W-44, W-45)."""

import uuid
from datetime import datetime

from sqlalchemy.orm import Session

from app.core.clock import Clock
from app.core.errors import ValidationFailedError
from app.core.local_time import LocalTime
from app.domain.audit_action import AuditAction
from app.domain.notification import Notification
from app.domain.notification_event import NotificationEvent
from app.domain.permission import Permission
from app.domain.project import Project
from app.domain.role_permissions import ROLE_PERMISSIONS
from app.domain.task import Task
from app.domain.task_status import TaskStatus
from app.domain.user import User
from app.infrastructure.repositories.project_repository import ProjectRepository
from app.infrastructure.repositories.task_repository import TaskRepository
from app.infrastructure.repositories.user_repository import UserRepository
from app.services.audit_service import AuditService


class TaskService:
    """Lists tasks per project and per engineer and applies the engineer's or Org Admin's changes.

    Every creation, assignment, due-date and status change is audited (FR-17.5); a new assignee
    receives an in-app alert (Figure 3.39). Implements FR-17.2, FR-17.3, FR-17.4, FR-17.5.
    """

    def __init__(self, session: Session, actor: User, clock: Clock, local_time: LocalTime) -> None:
        """Bind the service to the request's session, the signed-in user, the clock and the local time zone."""
        self._session = session
        self._actor = actor
        self._clock = clock
        self._local_time = local_time
        self._tasks = TaskRepository(session, actor.org_id)
        self._projects = ProjectRepository(session, actor.org_id)
        self._users = UserRepository(session, actor.org_id)
        self._audit = AuditService(session)

    def project_tasks(self, project_id: uuid.UUID, assignee_id: uuid.UUID | None) -> list[tuple[Task, str, str | None]]:
        """The project's tasks, optionally of one engineer (W-44). Implements FR-17.3."""
        return self._tasks.listing(self._projects.get(project_id).project_id, assignee_id)

    def engineer_tasks(self, assignee_id: uuid.UUID) -> list[tuple[Task, str, str | None]]:
        """One engineer's tasks across the organisation's projects (W-44 "My tasks"). Implements FR-17.3."""
        return self._tasks.listing(None, assignee_id)

    def assignees(self) -> list[User]:
        """Active users of the organisation whose role may work on tasks (W-45 assignee list). Implements FR-17.2."""
        return [user for user in self._users.list_active() if self._may_work_on_tasks(user)]

    def create(self, project_id: uuid.UUID, title: str, due_date: datetime, assignee_id: uuid.UUID | None) -> Task:
        """Add a task by hand, optionally assigned (W-45). Implements FR-17.2, FR-17.5."""
        project = self._projects.get(project_id)
        task = Task.create(project.project_id, title, self._local_time.aware(due_date))
        self._session.add(task)
        self._audit.record(
            self._actor,
            AuditAction.TASK_CREATION,
            {"source": "manual", "task": task.title, "due_date": task.due_date.isoformat()},
            project,
        )
        if assignee_id is not None:
            self._assign(project, task, assignee_id)
        self._session.commit()
        return task

    def update(
        self,
        project_id: uuid.UUID,
        task_id: uuid.UUID,
        assignee_id: uuid.UUID | None,
        due_date: datetime,
        status: TaskStatus,
    ) -> Task:
        """Apply the assignee, due date and status of W-45; each actual change is audited.

        Implements FR-17.2, FR-17.5.
        """
        project = self._projects.get(project_id)
        task = self._tasks.in_project(project.project_id, task_id)
        if assignee_id != task.assignee_id:
            self._assign(project, task, assignee_id)
        due_date = self._local_time.aware(due_date)
        if due_date != task.due_date:
            previous_due_date = task.change_due_date(due_date, self._clock.now())
            self._record(
                project,
                task,
                AuditAction.TASK_DUE_DATE_CHANGE,
                {"from": previous_due_date.isoformat(), "to": due_date.isoformat()},
            )
        if status != task.status:
            previous_status = task.update_status(status)
            self._record(
                project, task, AuditAction.TASK_STATUS_CHANGE, {"from": previous_status.value, "to": status.value}
            )
        self._session.commit()
        return task

    def _assign(self, project: Project, task: Task, assignee_id: uuid.UUID | None) -> None:
        assignee = self._users.get(assignee_id) if assignee_id is not None else None
        if assignee is not None and not (assignee.is_active and self._may_work_on_tasks(assignee)):
            raise ValidationFailedError("Tasks can be assigned only to active engineers or Org Admins.")
        task.assign_to(assignee_id)
        self._record(project, task, AuditAction.TASK_ASSIGNMENT, {"assignee": assignee.name if assignee else None})
        # No alert for assigning a task to oneself: the user already knows.
        if assignee is not None and assignee.user_id != self._actor.user_id:
            self._session.add(
                Notification.send(assignee.user_id, project.project_id, NotificationEvent.TASK_ASSIGNED, task.link)
            )

    def _record(self, project: Project, task: Task, action: AuditAction, details: dict) -> None:
        self._audit.record(self._actor, action, {"task": task.title, **details}, project)

    @staticmethod
    def _may_work_on_tasks(user: User) -> bool:
        return Permission.MANAGE_TASKS in ROLE_PERMISSIONS[user.role]
