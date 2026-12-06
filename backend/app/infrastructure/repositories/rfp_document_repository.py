"""RFP documents of one organisation (FR-1.1, FR-1.7)."""

import uuid
from typing import ClassVar

from app.core.errors import NotFoundError
from app.domain.project import Project
from app.domain.rfp_document import RFPDocument
from app.infrastructure.repositories.org_scoped_repository import OrgScopedRepository


class RfpDocumentRepository(OrgScopedRepository[RFPDocument]):
    """Loads uploaded RFPs through their project's organisation. Implements FR-1.1, FR-1.7, FR-12.2."""

    _model: ClassVar = RFPDocument
    _path: ClassVar = ((Project, Project.project_id == RFPDocument.project_id),)

    def latest_for_project(self, project_id: uuid.UUID) -> RFPDocument:
        """The most recent RFP of a project, or NotFoundError when none was uploaded."""
        statement = self._select().where(RFPDocument.project_id == project_id).order_by(RFPDocument.uploaded_at.desc())
        document = self._session.scalars(statement).first()
        if document is None:
            raise NotFoundError("No RFP has been uploaded for this project.")
        return document
