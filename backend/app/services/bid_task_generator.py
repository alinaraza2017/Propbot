"""Generation of bid tasks from the checklist (Project.generateTasks(), Figure 3.39)."""

from sqlalchemy.orm import Session

from app.core.clock import Clock
from app.domain.audit_action import AuditAction
from app.domain.project import Project
from app.domain.task import Task
from app.domain.task_due_date_policy import TaskDueDatePolicy
from app.domain.user import User
from app.infrastructure.repositories.task_repository import TaskRepository
from app.services.audit_service import AuditService


class BidTaskGenerator:
    """Creates one task per checklist item once the closing date is known.

    It runs when the closing date is confirmed and whenever checklist items are added, and
    creates tasks only for items that have none, so it is safe to call repeatedly. Without a
    closing date nothing is created (Table 2.55: task creation is deferred). Proposal-section
    tasks are outside Phase 1 (decision I84). Changes are staged; the caller commits.
    Implements FR-17.1, FR-17.5.
    """

    def __init__(self, session: Session, actor: User, policy: TaskDueDatePolicy, clock: Clock) -> None:
        """Bind the generator to the request's session, the signed-in user, the due-date policy and the clock."""
        self._session = session
        self._actor = actor
        self._policy = policy
        self._clock = clock
        self._tasks = TaskRepository(session, actor.org_id)
        self._audit = AuditService(session)

    def generate(self, project: Project) -> int:
        """Create the missing checklist-item tasks of `project`; return how many were created. Implements FR-17.1."""
        if project.closing_date is None:
            return 0
        self._session.flush()
        items = self._tasks.checklist_items_without_task(project.project_id)
        now = self._clock.now()
        due_date = self._policy.checklist_item_due_date(project.closing_date, now)
        for item in items:
            self._session.add(Task.create(project.project_id, item.document_name, due_date, item.item_id))
        if items:
            self._audit.record(
                self._actor,
                AuditAction.TASK_CREATION,
                {"source": "checklist", "task_count": len(items), "due_date": due_date.isoformat()},
                project,
            )
        return len(items)
