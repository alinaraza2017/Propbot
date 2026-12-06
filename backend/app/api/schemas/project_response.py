"""A project on the dashboard, in vault search and on project screens (W-05, W-25, W-47)."""

import uuid
from datetime import datetime

from pydantic import BaseModel

from app.domain.project_status import ProjectStatus
from app.domain.project_summary import ProjectSummary


class ProjectResponse(BaseModel):
    """Name, client, status, dates, team and equipment of a project. Implements FR-9.3, FR-9.6."""

    project_id: uuid.UUID
    name: str
    telecom_client: str
    status: ProjectStatus
    closing_date: datetime | None
    created_at: datetime
    member_ids: list[uuid.UUID]
    member_names: list[str]
    equipment_types: list[str]

    @classmethod
    def of(cls, summary: ProjectSummary) -> "ProjectResponse":
        """Build the response from a project summary."""
        project = summary.project
        return cls(
            project_id=project.project_id,
            name=project.name,
            telecom_client=project.telecom_client,
            status=project.status,
            closing_date=project.closing_date,
            created_at=project.created_at,
            member_ids=list(summary.member_ids),
            member_names=list(summary.member_names),
            equipment_types=list(summary.equipment_types),
        )
