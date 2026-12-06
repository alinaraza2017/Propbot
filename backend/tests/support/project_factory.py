"""Creates projects with an RFP, sections and entities directly in the test database."""

import uuid
from decimal import Decimal

from sqlalchemy.orm import Session

from app.domain.entity_type import EntityType
from app.domain.extracted_entity import ExtractedEntity
from app.domain.project import Project
from app.domain.project_member import ProjectMember
from app.domain.rfp_document import RFPDocument
from app.domain.rfp_section import RFPSection
from app.domain.section_category import SectionCategory
from app.domain.user import User
from app.infrastructure.repositories.project_repository import ProjectRepository


class ProjectFactory:
    """Builds indexed projects for search, vault and timeline tests."""

    def __init__(self, session: Session) -> None:
        """Keep the test session."""
        self._session = session

    def project(
        self, owner: User, name: str, telecom_client: str, section_text: str = "", equipment: tuple[str, ...] = ()
    ) -> Project:
        """Create a project led by `owner`, with one technical section and its equipment entities."""
        project = Project(project_id=uuid.uuid4(), org_id=owner.org_id, name=name, telecom_client=telecom_client)
        self._session.add(project)
        self._session.flush()
        self._session.add(ProjectMember(project_id=project.project_id, user_id=owner.user_id))
        document = RFPDocument(
            document_id=uuid.uuid4(),
            project_id=project.project_id,
            file_name=f"{name}.pdf",
            file_type="pdf",
            size_mb=Decimal("1.00"),
            file_path=f"{owner.org_id}/{project.project_id}/RFP/{name}.pdf",
            uploaded_by=owner.user_id,
        )
        self._session.add(document)
        self._session.flush()
        section = RFPSection(
            section_id=uuid.uuid4(),
            document_id=document.document_id,
            position=1,
            heading="Technical requirements",
            text=section_text,
            category=SectionCategory.TECHNICAL,
        )
        self._session.add(section)
        self._session.flush()
        for value in equipment:
            self._session.add(
                ExtractedEntity(section_id=section.section_id, entity_type=EntityType.EQUIPMENT.value, value=value)
            )
        self._session.flush()
        ProjectRepository(self._session, owner.org_id).refresh_search_vector(project.project_id)
        self._session.commit()
        return project
