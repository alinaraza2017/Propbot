"""Checklist items of the organisation's projects (FR-2.1-FR-2.7)."""

import uuid
from typing import ClassVar

from app.core.errors import NotFoundError
from app.domain.checklist_item import ChecklistItem
from app.domain.project import Project
from app.infrastructure.repositories.org_scoped_repository import OrgScopedRepository


class ChecklistItemRepository(OrgScopedRepository[ChecklistItem]):
    """Lists and loads checklist items through their project's organisation. Implements FR-2.4, FR-2.5, FR-12.2."""

    _model: ClassVar = ChecklistItem
    _path: ClassVar = ((Project, Project.project_id == ChecklistItem.project_id),)

    def for_project(self, project_id: uuid.UUID) -> list[ChecklistItem]:
        """The project's checklist: mandatory items first, then in creation order."""
        statement = (
            self._select()
            .where(ChecklistItem.project_id == project_id)
            .order_by(ChecklistItem.is_mandatory.desc(), ChecklistItem.created_at, ChecklistItem.document_name)
        )
        return list(self._session.scalars(statement))

    def in_project(self, project_id: uuid.UUID, item_id: uuid.UUID) -> ChecklistItem:
        """One item of the given project, or NotFoundError."""
        item = self.get(item_id)
        if item.project_id != project_id:
            raise NotFoundError("Checklist item not found.")
        return item

    def has_extracted_items(self, project_id: uuid.UUID) -> bool:
        """True once the checklist was generated from the RFP (custom items do not count)."""
        statement = (
            self._select(ChecklistItem.item_id)
            .where(ChecklistItem.project_id == project_id, ChecklistItem.is_custom.is_(False))
            .limit(1)
        )
        return self._session.scalar(statement) is not None
