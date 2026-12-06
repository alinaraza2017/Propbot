"""Body of a project status change."""

from pydantic import BaseModel

from app.domain.project_status import ProjectStatus


class ProjectStatusRequest(BaseModel):
    """The new status: active, submitted, won or lost. Implements FR-9.6."""

    status: ProjectStatus
