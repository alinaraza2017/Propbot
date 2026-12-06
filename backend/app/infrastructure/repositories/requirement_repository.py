"""Requirement registry of the organisation's projects (FR-1.10)."""

import uuid
from typing import ClassVar

from sqlalchemy import func

from app.core.errors import NotFoundError
from app.domain.project import Project
from app.domain.requirement import Requirement
from app.domain.rfp_section import RFPSection
from app.domain.section_category import SectionCategory
from app.infrastructure.repositories.org_scoped_repository import OrgScopedRepository


class RequirementRepository(OrgScopedRepository[Requirement]):
    """Lists and numbers the requirements of a project. Implements FR-1.10, FR-12.2."""

    _model: ClassVar = Requirement
    _path: ClassVar = ((Project, Project.project_id == Requirement.project_id),)

    def for_project(self, project_id: uuid.UUID) -> list[tuple[Requirement, SectionCategory | None]]:
        """The project's registry ordered by requirement ID, each with the category of its source section."""
        statement = (
            self._select(Requirement, RFPSection.category)
            .outerjoin(RFPSection, RFPSection.section_id == Requirement.section_id)
            .where(Requirement.project_id == project_id)
            .order_by(func.length(Requirement.req_code), Requirement.req_code)
        )
        return [(requirement, category) for requirement, category in self._session.execute(statement)]

    def in_project(self, project_id: uuid.UUID, requirement_id: uuid.UUID) -> Requirement:
        """One requirement of the given project, or NotFoundError."""
        requirement = self.get(requirement_id)
        if requirement.project_id != project_id:
            raise NotFoundError("Requirement not found.")
        return requirement

    def last_number(self, project_id: uuid.UUID) -> int:
        """Highest REQ number used in the project (0 when none), so IDs stay unique. Implements FR-1.10."""
        statement = self._select(Requirement.req_code).where(Requirement.project_id == project_id)
        # Compared as numbers, because "REQ-1000" sorts before "REQ-999" as text.
        return max((Requirement.number_of(code) for code in self._session.scalars(statement)), default=0)
