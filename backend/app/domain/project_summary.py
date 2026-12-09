"""A project as listed on the dashboard and in vault search results (W-05, W-25, W-47)."""

import uuid
from dataclasses import dataclass

from app.domain.project import Project


@dataclass(frozen=True)
class ProjectSummary:
    """The project with its team and the equipment named in its RFP. Implements FR-9.3, FR-9.6."""

    project: Project
    member_ids: tuple[uuid.UUID, ...]
    member_names: tuple[str, ...]
    equipment_types: tuple[str, ...]
