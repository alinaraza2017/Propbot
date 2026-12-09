"""Projects of one organisation and the vault full-text search (FR-9.3, FR-9.6)."""

import uuid
from typing import ClassVar, Final

from sqlalchemy import Select, exists, func, literal_column, select, update

from app.domain.entity_type import EntityType
from app.domain.extracted_entity import ExtractedEntity
from app.domain.project import Project
from app.domain.project_member import ProjectMember
from app.domain.project_search_criteria import ProjectSearchCriteria
from app.domain.project_summary import ProjectSummary
from app.domain.rfp_document import RFPDocument
from app.domain.rfp_section import RFPSection
from app.domain.user import User
from app.infrastructure.repositories.org_scoped_repository import OrgScopedRepository

_TEXT_SEARCH_CONFIG: Final = "english"


class ProjectRepository(OrgScopedRepository[Project]):
    """Loads, searches and indexes the projects of the caller's organisation.

    The search vector holds the project name and telecom client (weight A),
    the equipment and other entities found in the RFP (weight B) and the RFP
    section text (weight C); it is queried with websearch_to_tsquery through
    the GIN index. Implements FR-9.3, FR-9.6, FR-12.2, PER-5.
    """

    _model: ClassVar = Project

    def search(self, criteria: ProjectSearchCriteria) -> list[ProjectSummary]:
        """Projects matching the criteria, best text match first, otherwise newest first. Implements FR-9.3."""
        statement = self._filtered(criteria)
        if criteria.text:
            query = func.websearch_to_tsquery(_TEXT_SEARCH_CONFIG, criteria.text)
            statement = statement.where(Project.search_vector.op("@@")(query)).order_by(
                func.ts_rank(Project.search_vector, query).desc(), Project.created_at.desc()
            )
        else:
            statement = statement.order_by(Project.created_at.desc())
        return self._summaries(list(self._session.scalars(statement)))

    def summary(self, project: Project) -> ProjectSummary:
        """The summary of one project."""
        return self._summaries([project])[0]

    def telecom_clients(self) -> list[str]:
        """Distinct telecom clients of the organisation's projects (filter list)."""
        statement = self._select(Project.telecom_client).distinct().order_by(Project.telecom_client)
        return list(self._session.scalars(statement))

    def equipment_types(self) -> list[str]:
        """Distinct equipment entities found in the organisation's RFPs (filter list)."""
        statement = (
            self._select(ExtractedEntity.value)
            .select_from(Project)
            .join(RFPDocument, RFPDocument.project_id == Project.project_id)
            .join(RFPSection, RFPSection.document_id == RFPDocument.document_id)
            .join(ExtractedEntity, ExtractedEntity.section_id == RFPSection.section_id)
            .where(ExtractedEntity.entity_type == EntityType.EQUIPMENT.value)
            .distinct()
            .order_by(ExtractedEntity.value)
        )
        return list(self._session.scalars(statement))

    def refresh_search_vector(self, project_id: uuid.UUID) -> None:
        """Rebuild the tsvector of a project from its name, client, entities and RFP text. Implements FR-9.3."""
        project = self.get(project_id)
        sections = (
            select(func.string_agg(RFPSection.heading + " " + RFPSection.text, " "))
            .join(RFPDocument, RFPDocument.document_id == RFPSection.document_id)
            .where(RFPDocument.project_id == project.project_id)
            .scalar_subquery()
        )
        entities = (
            select(func.string_agg(ExtractedEntity.value, " "))
            .join(RFPSection, RFPSection.section_id == ExtractedEntity.section_id)
            .join(RFPDocument, RFPDocument.document_id == RFPSection.document_id)
            .where(RFPDocument.project_id == project.project_id)
            .scalar_subquery()
        )
        vector = (
            self._weighted(Project.name + " " + Project.telecom_client, "A")
            .op("||")(self._weighted(func.coalesce(entities, ""), "B"))
            .op("||")(self._weighted(func.coalesce(sections, ""), "C"))
        )
        self._session.execute(
            update(Project).where(Project.project_id == project.project_id).values(search_vector=vector)
        )

    def _filtered(self, criteria: ProjectSearchCriteria) -> Select:
        statement = self._select()
        conditions = [
            (criteria.telecom_client, lambda value: Project.telecom_client == value),
            (criteria.status, lambda value: Project.status == value),
            (criteria.date_from, lambda value: Project.created_at >= value),
            (criteria.date_to, lambda value: Project.created_at <= value),
            (criteria.equipment_type, self._mentions_equipment),
        ]
        for value, condition in conditions:
            if value:
                statement = statement.where(condition(value))
        return statement

    @staticmethod
    def _mentions_equipment(equipment: str):
        return exists(
            select(ExtractedEntity.entity_id)
            .join(RFPSection, RFPSection.section_id == ExtractedEntity.section_id)
            .join(RFPDocument, RFPDocument.document_id == RFPSection.document_id)
            .where(
                RFPDocument.project_id == Project.project_id,
                ExtractedEntity.entity_type == EntityType.EQUIPMENT.value,
                ExtractedEntity.value.ilike(equipment),
            )
        )

    @staticmethod
    def _weighted(text_expression, weight: str):
        # The weight is one of the constant labels A-D chosen in this class, never user input.
        return func.setweight(func.to_tsvector(_TEXT_SEARCH_CONFIG, text_expression), literal_column(f"'{weight}'"))

    def _summaries(self, projects: list[Project]) -> list[ProjectSummary]:
        project_ids = [project.project_id for project in projects]
        members: dict[uuid.UUID, list[tuple[uuid.UUID, str]]] = {project_id: [] for project_id in project_ids}
        member_rows = self._session.execute(
            select(ProjectMember.project_id, User.user_id, User.name)
            .join(User, User.user_id == ProjectMember.user_id)
            .where(ProjectMember.project_id.in_(project_ids), User.org_id == self._org_id)
            .order_by(User.name)
        )
        for project_id, user_id, name in member_rows:
            members[project_id].append((user_id, name))
        equipment: dict[uuid.UUID, list[str]] = {project_id: [] for project_id in project_ids}
        equipment_rows = self._session.execute(
            select(RFPDocument.project_id, ExtractedEntity.value)
            .join(RFPSection, RFPSection.document_id == RFPDocument.document_id)
            .join(ExtractedEntity, ExtractedEntity.section_id == RFPSection.section_id)
            .where(RFPDocument.project_id.in_(project_ids), ExtractedEntity.entity_type == EntityType.EQUIPMENT.value)
            .distinct()
            .order_by(ExtractedEntity.value)
        )
        for project_id, value in equipment_rows:
            equipment[project_id].append(value)
        return [
            ProjectSummary(
                project,
                tuple(user_id for user_id, _ in members[project.project_id]),
                tuple(name for _, name in members[project.project_id]),
                tuple(equipment[project.project_id]),
            )
            for project in projects
        ]
