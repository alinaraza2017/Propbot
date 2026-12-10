"""Audit log writing, filtering, CSV export and project timeline (Module 15)."""

import csv
import io
import json
import uuid
from collections.abc import Iterator
from typing import Any, Final

from sqlalchemy.orm import Session

from app.domain.audit_action import AuditAction
from app.domain.audit_criteria import AuditCriteria
from app.domain.audit_log import AuditLog
from app.domain.project import Project
from app.domain.user import User
from app.infrastructure.repositories.audit_log_repository import AuditLogRepository

PLATFORM_ORG_ID: Final = uuid.UUID(int=0)
SYSTEM_USER_NAME: Final = "PropBot daily task check"
_CSV_HEADER: Final = ["timestamp", "user_id", "user_name", "action_type", "project_id", "project_name", "details_json"]


class AuditService:
    """Writes an audit record in the same transaction as the action it describes (Table 2.52).

    Implements FR-15.1, FR-15.2, FR-15.3, FR-15.5, FR-15.6.
    """

    def __init__(self, session: Session) -> None:
        """Bind the service to the request's session."""
        self._session = session

    def record(
        self,
        actor: User,
        action: AuditAction,
        details: dict[str, Any],
        project: Project | None = None,
        org_id: uuid.UUID | None = None,
    ) -> AuditLog:
        """Stage the audit record of `action`; it is committed with the action. Implements FR-15.1, FR-15.2.

        Super Admin actions outside an organisation use the nil UUID (decision I9).
        """
        owner = org_id or (project.org_id if project else None) or actor.org_id or PLATFORM_ORG_ID
        record = AuditLog.record(
            owner, actor.user_id, actor.name, action, (project.project_id, project.name) if project else None, details
        )
        self._session.add(record)
        return record

    def record_system(self, action: AuditAction, details: dict[str, Any], project: Project) -> AuditLog:
        """Stage the audit record of a change made by a scheduled job, not by a user. Implements FR-15.1, FR-17.5.

        The job has no user account, so the nil UUID and a fixed name stand for it (decision I86).
        """
        record = AuditLog.record(
            project.org_id, PLATFORM_ORG_ID, SYSTEM_USER_NAME, action, (project.project_id, project.name), details
        )
        self._session.add(record)
        return record

    def filter(self, org_id: uuid.UUID, criteria: AuditCriteria, offset: int, limit: int) -> tuple[list[AuditLog], int]:
        """One page of the organisation's audit log matching `criteria`. Implements FR-15.3."""
        return AuditLogRepository(self._session, org_id).filter(criteria, offset, limit)

    def action_types(self, org_id: uuid.UUID) -> list[str]:
        """Action types that occur in the organisation's log. Implements FR-15.3."""
        return AuditLogRepository(self._session, org_id).action_types()

    def export_csv(self, org_id: uuid.UUID, criteria: AuditCriteria) -> Iterator[str]:
        """Yield the filtered log as CSV lines (header first). Implements FR-15.5."""
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(_CSV_HEADER)
        for record in AuditLogRepository(self._session, org_id).stream(criteria):
            writer.writerow(
                [
                    record.timestamp.isoformat(),
                    record.user_id,
                    record.user_name,
                    record.action_type,
                    record.project_id or "",
                    record.project_name or "",
                    json.dumps(record.details_json, sort_keys=True),
                ]
            )
            yield buffer.getvalue()
            buffer.seek(0)
            buffer.truncate()
        yield buffer.getvalue()

    def timeline(self, org_id: uuid.UUID, project_id: uuid.UUID) -> list[AuditLog]:
        """All events of one project, oldest first. Implements FR-15.6."""
        return AuditLogRepository(self._session, org_id).timeline(project_id)
