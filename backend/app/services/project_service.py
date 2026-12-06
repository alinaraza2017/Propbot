"""Project dashboard, vault search, status and timeline (Module 9, FR-15.6)."""

import uuid

from sqlalchemy.orm import Session

from app.domain.audit_action import AuditAction
from app.domain.audit_log import AuditLog
from app.domain.project_search_criteria import ProjectSearchCriteria
from app.domain.project_status import ProjectStatus
from app.domain.project_summary import ProjectSummary
from app.domain.user import User
from app.infrastructure.repositories.audit_log_repository import AuditLogRepository
from app.infrastructure.repositories.project_repository import ProjectRepository
from app.services.audit_service import AuditService


class ProjectService:
    """Searches the organisation's projects and changes their status (Figure 3.16, Figure 3.48).

    Implements FR-9.3, FR-9.6, FR-15.6.
    """

    def __init__(self, session: Session, actor: User) -> None:
        """Bind the service to the request's session and the signed-in user."""
        self._session = session
        self._actor = actor
        self._projects = ProjectRepository(session, actor.org_id)
        self._audit = AuditService(session)

    def search(self, criteria: ProjectSearchCriteria) -> list[ProjectSummary]:
        """Full-text search with filters, scoped to the organisation. Implements FR-9.3, FR-12.2."""
        return self._projects.search(criteria)

    def get(self, project_id: uuid.UUID) -> ProjectSummary:
        """One project of the organisation."""
        return self._projects.summary(self._projects.get(project_id))

    def filter_options(self) -> tuple[list[str], list[str]]:
        """Telecom clients and equipment types that occur in the organisation's projects. Implements FR-9.3."""
        return self._projects.telecom_clients(), self._projects.equipment_types()

    def set_status(self, project_id: uuid.UUID, status: ProjectStatus) -> ProjectSummary:
        """Change the status along Figure 3.48 and audit it. Implements FR-9.6."""
        project = self._projects.get(project_id)
        previous = project.set_status(status)
        self._audit.record(
            self._actor, AuditAction.STATUS_CHANGE, {"from": previous.value, "to": status.value}, project=project
        )
        self._session.commit()
        return self._projects.summary(project)

    def timeline(self, project_id: uuid.UUID) -> list[AuditLog]:
        """All audit events of the project, oldest first. Implements FR-15.6."""
        project = self._projects.get(project_id)
        return AuditLogRepository(self._session, self._actor.org_id).timeline(project.project_id)
