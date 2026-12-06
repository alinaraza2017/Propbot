"""Filter of the audit log (FR-15.3)."""

import uuid
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class AuditCriteria:
    """User, project, action type and date range; empty fields do not filter. Implements FR-15.3."""

    user_id: uuid.UUID | None = None
    project_id: uuid.UUID | None = None
    action_type: str | None = None
    date_from: datetime | None = None
    date_to: datetime | None = None
