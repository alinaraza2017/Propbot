"""Bid task endpoints (Module 17, W-44, W-45)."""

import uuid

from fastapi import APIRouter, Depends

from app.api.app_container import AppContainer
from app.api.dependencies import get_container, get_task_service, require
from app.api.schemas.task_assignee_response import TaskAssigneeResponse
from app.api.schemas.task_create_request import TaskCreateRequest
from app.api.schemas.task_response import TaskResponse
from app.api.schemas.task_update_request import TaskUpdateRequest
from app.domain.permission import Permission
from app.domain.user import User
from app.services.task_service import TaskService

router = APIRouter(tags=["tasks"])
_PROJECT_TASKS = "/projects/{project_id}/tasks"
_viewer = require(Permission.VIEW_PROJECTS)
_editor = [Depends(require(Permission.MANAGE_TASKS))]


@router.get(_PROJECT_TASKS, response_model=list[TaskResponse], dependencies=[Depends(_viewer)])
def project_tasks(
    project_id: uuid.UUID,
    assignee_id: uuid.UUID | None = None,
    service: TaskService = Depends(get_task_service),
    container: AppContainer = Depends(get_container),
) -> list[TaskResponse]:
    """The project's tasks, optionally of one engineer, overdue ones flagged (W-44). Implements FR-17.3."""
    now = container.clock.now()
    return [TaskResponse.of(row, now) for row in service.project_tasks(project_id, assignee_id)]


@router.post(_PROJECT_TASKS, response_model=list[TaskResponse], dependencies=_editor)
def create_task(
    project_id: uuid.UUID,
    body: TaskCreateRequest,
    service: TaskService = Depends(get_task_service),
    container: AppContainer = Depends(get_container),
) -> list[TaskResponse]:
    """Add a task by hand (W-45); returns the project's updated task list. Implements FR-17.2, FR-17.5."""
    service.create(project_id, body.title, body.due_date, body.assignee_id)
    now = container.clock.now()
    return [TaskResponse.of(row, now) for row in service.project_tasks(project_id, None)]


@router.put(f"{_PROJECT_TASKS}/{{task_id}}", response_model=list[TaskResponse], dependencies=_editor)
def update_task(
    project_id: uuid.UUID,
    task_id: uuid.UUID,
    body: TaskUpdateRequest,
    service: TaskService = Depends(get_task_service),
    container: AppContainer = Depends(get_container),
) -> list[TaskResponse]:
    """Change the assignee, due date and status (W-45); returns the updated list. Implements FR-17.2, FR-17.5."""
    service.update(project_id, task_id, body.assignee_id, body.due_date, body.status)
    now = container.clock.now()
    return [TaskResponse.of(row, now) for row in service.project_tasks(project_id, None)]


@router.get("/tasks", response_model=list[TaskResponse])
def engineer_tasks(
    assignee_id: uuid.UUID | None = None,
    user: User = Depends(_viewer),
    service: TaskService = Depends(get_task_service),
    container: AppContainer = Depends(get_container),
) -> list[TaskResponse]:
    """One engineer's tasks across projects, by default the signed-in user's (W-44). Implements FR-17.3."""
    now = container.clock.now()
    return [TaskResponse.of(row, now) for row in service.engineer_tasks(assignee_id or user.user_id)]


@router.get("/tasks/assignees", response_model=list[TaskAssigneeResponse], dependencies=_editor)
def task_assignees(service: TaskService = Depends(get_task_service)) -> list[TaskAssigneeResponse]:
    """Users a task can be assigned to (W-45). Implements FR-17.2."""
    return [TaskAssigneeResponse.of(user) for user in service.assignees()]
