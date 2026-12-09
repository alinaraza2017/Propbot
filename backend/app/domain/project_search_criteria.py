"""Vault search input (FR-9.3)."""

from dataclasses import dataclass
from datetime import datetime

from app.domain.project_status import ProjectStatus


@dataclass(frozen=True)
class ProjectSearchCriteria:
    """Search terms and filters; empty fields do not filter. Implements FR-9.3."""

    text: str | None = None
    telecom_client: str | None = None
    equipment_type: str | None = None
    date_from: datetime | None = None
    date_to: datetime | None = None
    status: ProjectStatus | None = None
