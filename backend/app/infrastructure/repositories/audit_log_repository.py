"""Reads and inserts audit records of one organisation (FR-15.1-FR-15.6)."""

import uuid
from collections.abc import Iterator
from typing import ClassVar

from sqlalchemy import Select, func

from app.domain.audit_criteria import AuditCriteria
from app.domain.audit_log import AuditLog
from app.infrastructure.repositories.org_scoped_repository import OrgScopedRepository


class AuditLogRepository(OrgScopedRepository[AuditLog]):
    """Insert-only access to audit_logs: there is no update or delete method (FR-15.4).

    Implements FR-15.1, FR-15.3, FR-15.5, FR-15.6.
    """

    _model: ClassVar = AuditLog

    def filter(self, criteria: AuditCriteria, offset: int, limit: int) -> tuple[list[AuditLog], int]:
        """One page of matching records, newest first, and the total number of matches. Implements FR-15.3."""
        statement = self._filtered(criteria)
        total = self._session.scalar(statement.with_only_columns(func.count()).order_by(None)) or 0
        page = self._session.scalars(statement.order_by(AuditLog.log_id.desc()).offset(offset).limit(limit))
        return list(page), total

    def stream(self, criteria: AuditCriteria) -> Iterator[AuditLog]:
        """Every matching record, newest first, for the CSV export. Implements FR-15.5."""
        statement = self._filtered(criteria).order_by(AuditLog.log_id.desc()).execution_options(yield_per=500)
        yield from self._session.scalars(statement)

    def timeline(self, project_id: uuid.UUID) -> list[AuditLog]:
        """Every record of a project in chronological order. Implements FR-15.6."""
        statement = self._select().where(AuditLog.project_id == project_id).order_by(AuditLog.log_id)
        return list(self._session.scalars(statement))

    def action_types(self) -> list[str]:
        """Distinct action types present in this organisation's log (filter choices on W-41)."""
        statement = self._select(AuditLog.action_type).distinct().order_by(AuditLog.action_type)
        return list(self._session.scalars(statement))

    def _filtered(self, criteria: AuditCriteria) -> Select:
        conditions = [
            (criteria.user_id, lambda value: AuditLog.user_id == value),
            (criteria.project_id, lambda value: AuditLog.project_id == value),
            (criteria.action_type, lambda value: AuditLog.action_type == value),
            (criteria.date_from, lambda value: AuditLog.timestamp >= value),
            (criteria.date_to, lambda value: AuditLog.timestamp <= value),
        ]
        statement = self._select()
        for value, condition in conditions:
            if value is not None:
                statement = statement.where(condition(value))
        return statement
