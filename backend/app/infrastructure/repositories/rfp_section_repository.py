"""Sections and extracted entities of the organisation's RFPs (FR-1.3, FR-1.4, FR-1.8)."""

import uuid
from typing import ClassVar

from sqlalchemy import delete

from app.domain.extracted_entity import ExtractedEntity
from app.domain.project import Project
from app.domain.rfp_document import RFPDocument
from app.domain.rfp_section import RFPSection
from app.infrastructure.repositories.org_scoped_repository import OrgScopedRepository


class RfpSectionRepository(OrgScopedRepository[RFPSection]):
    """Loads, lists and replaces the sections of an RFP. Implements FR-1.3, FR-1.4, FR-1.8, FR-12.2."""

    _model: ClassVar = RFPSection
    _path: ClassVar = (
        (RFPDocument, RFPDocument.document_id == RFPSection.document_id),
        (Project, Project.project_id == RFPDocument.project_id),
    )

    def for_document(self, document_id: uuid.UUID) -> list[RFPSection]:
        """Sections of one document in reading order."""
        statement = self._select().where(RFPSection.document_id == document_id).order_by(RFPSection.position)
        return list(self._session.scalars(statement))

    def entities_for_document(self, document_id: uuid.UUID) -> list[ExtractedEntity]:
        """Entities extracted from the sections of one document. Implements FR-1.4."""
        statement = (
            self._select(ExtractedEntity)
            .select_from(RFPSection)
            .join(ExtractedEntity, ExtractedEntity.section_id == RFPSection.section_id)
            .where(RFPSection.document_id == document_id)
            .order_by(RFPSection.position, ExtractedEntity.entity_type, ExtractedEntity.value)
        )
        return list(self._session.scalars(statement))

    def delete_for_document(self, document_id: uuid.UUID) -> None:
        """Remove the sections and entities of a failed parse before it is retried (Figure 3.49)."""
        section_ids = [section.section_id for section in self.for_document(document_id)]
        if section_ids:
            self._session.execute(delete(ExtractedEntity).where(ExtractedEntity.section_id.in_(section_ids)))
            self._session.execute(delete(RFPSection).where(RFPSection.section_id.in_(section_ids)))
