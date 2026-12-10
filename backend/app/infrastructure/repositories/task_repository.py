"""Bid tasks of the organisation's projects (FR-17.1-FR-17.3)."""

import uuid
from typing import ClassVar

from sqlalchemy import select
from sqlalchemy.orm import aliased

from app.core.errors import NotFoundError
from app.domain.checklist_item import ChecklistItem
from app.domain.project import Project
from app.domain.task import Task
from app.domain.user import User
from app.infrastructure.repositories.org_scoped_repository import OrgScopedRepository

_Assignee = aliased(User)


class TaskRepository(OrgScopedRepository[Task]):
    """Lists and loads tasks through their project's organisation. Implements FR-17.3, FR-12.2."""

    _model: ClassVar = Task
    _path: ClassVar = ((Project, Project.project_id == Task.project_id),)

    def listing(
        self, project_id: uuid.UUID | None, assignee_id: uuid.UUID | None
    ) -> list[tuple[Task, str, str | None]]:
        """(task, project name, assignee name) per project and/or per engineer, earliest due date first."""
        statement = (
            self._select(Task, Project.name, _Assignee.name)
            .outerjoin(_Assignee, _Assignee.user_id == Task.assignee_id)
            .order_by(Task.due_date, Task.title)
        )
        if project_id is not None:
            statement = statement.where(Task.project_id == project_id)
        if assignee_id is not None:
            statement = statement.where(Task.assignee_id == assignee_id)
        return list(self._session.execute(statement).tuples())

    def in_project(self, project_id: uuid.UUID, task_id: uuid.UUID) -> Task:
        """One task of the given project, or NotFoundError."""
        task = self.get(task_id)
        if task.project_id != project_id:
            raise NotFoundError("Task not found.")
        return task

    def checklist_items_without_task(self, project_id: uuid.UUID) -> list[ChecklistItem]:
        """Checklist items of the project for which no task was generated yet (generation is idempotent)."""
        has_task = select(Task.task_id).where(Task.checklist_item_id == ChecklistItem.item_id).exists()
        statement = (
            select(ChecklistItem)
            .join(Project, Project.project_id == ChecklistItem.project_id)
            .where(Project.org_id == self._org_id, ChecklistItem.project_id == project_id, ~has_task)
            .order_by(ChecklistItem.created_at, ChecklistItem.document_name)
        )
        return list(self._session.scalars(statement))
