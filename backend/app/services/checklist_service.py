"""Submission checklist generation and collection (Figure 3.28 without the evaluation step)."""

import uuid

from sqlalchemy.orm import Session

from app.ai.checklist_extractor import ChecklistExtractor
from app.ai.checklist_section import ChecklistSection
from app.core.clock import Clock
from app.core.errors import ConflictError
from app.domain.audit_action import AuditAction
from app.domain.checklist_item import ChecklistItem
from app.domain.parse_status import ParseStatus
from app.domain.team import Team
from app.domain.user import User
from app.domain.vault_folder import VaultFolder
from app.infrastructure.file_vault import FileVault
from app.infrastructure.repositories.checklist_item_repository import ChecklistItemRepository
from app.infrastructure.repositories.project_repository import ProjectRepository
from app.infrastructure.repositories.rfp_document_repository import RfpDocumentRepository
from app.infrastructure.repositories.rfp_section_repository import RfpSectionRepository
from app.security.file_kind import FileKind
from app.security.upload_validator import UploadValidator
from app.services.ai_usage_service import AiUsageService
from app.services.audit_service import AuditService
from app.services.audited_upload_validator import AuditedUploadValidator
from app.services.bid_task_generator import BidTaskGenerator

CHECKLIST_FEATURE = "checklist_extraction"
CHECKLIST_FILE_KINDS = frozenset(FileKind)


class ChecklistService:
    """Generates the checklist from the parsed RFP, adds custom items and records collected documents.

    Follows Figure 3.28: Project.generateChecklist() -> LLMClient.extractJson()
    -> EntityExtractor modal verb -> ChecklistItem; markCollected() stores the
    scanned file through FileVault. The evaluation step (FR-4.4) is outside
    Phase 1. New items get their bid tasks once the closing date is known (FR-17.1).
    Implements FR-2.1-FR-2.5, FR-2.7, OPS-3, FR-15.1, FR-17.1.
    """

    def __init__(
        self,
        session: Session,
        actor: User,
        extractor: ChecklistExtractor,
        validator: UploadValidator,
        vault: FileVault,
        clock: Clock,
        usage: AiUsageService,
        task_generator: BidTaskGenerator,
    ) -> None:
        """Bind the service to the request's session, the signed-in user and its collaborators."""
        self._session = session
        self._actor = actor
        self._extractor = extractor
        self._validator = AuditedUploadValidator(session, actor, validator)
        self._vault = vault
        self._clock = clock
        self._usage = usage
        self._task_generator = task_generator
        self._items = ChecklistItemRepository(session, actor.org_id)
        self._projects = ProjectRepository(session, actor.org_id)
        self._audit = AuditService(session)

    def items(self, project_id: uuid.UUID) -> list[ChecklistItem]:
        """The project's checklist (counts are derived from it, FR-2.5). Implements FR-2.4, FR-2.5."""
        return self._items.for_project(self._projects.get(project_id).project_id)

    def generate(self, project_id: uuid.UUID) -> list[ChecklistItem]:
        """Extract the checklist from the fully parsed RFP once. Implements FR-2.1, FR-2.2, FR-2.3."""
        project = self._projects.get(project_id)
        document = RfpDocumentRepository(self._session, self._actor.org_id).latest_for_project(project_id)
        if document.parse_status != ParseStatus.EXTRACTED:
            raise ConflictError("The checklist can be generated once the RFP has been fully parsed.")
        if self._items.has_extracted_items(project_id):
            raise ConflictError("The checklist has already been generated for this RFP.")
        sections = [
            ChecklistSection(section.position, section.heading, section.text, section.category)
            for section in RfpSectionRepository(self._session, self._actor.org_id).for_document(document.document_id)
        ]
        found, tokens = self._extractor.extract(sections)
        for item in found:
            self._session.add(
                ChecklistItem.create(
                    project_id, item.document_name, item.is_mandatory, item.team, False, item.source_sentence
                )
            )
        self._usage.record(project, CHECKLIST_FEATURE, self._extractor.model, tokens)
        self._audit.record(
            self._actor,
            AuditAction.CHECKLIST_GENERATION,
            {"item_count": len(found), "mandatory_count": sum(item.is_mandatory for item in found)},
            project,
        )
        self._task_generator.generate(project)
        self._session.commit()
        return self._items.for_project(project_id)

    def add_custom(
        self, project_id: uuid.UUID, document_name: str, is_mandatory: bool, team: Team, rfp_reference: str | None
    ) -> ChecklistItem:
        """Add an item the extraction missed; it starts outstanding (W-12). Implements FR-2.7."""
        project = self._projects.get(project_id)
        item = ChecklistItem.create(project_id, document_name, is_mandatory, team, True, rfp_reference or None)
        self._session.add(item)
        self._audit.record(
            self._actor,
            AuditAction.CHECKLIST_ITEM_ADDED,
            {"document_name": item.document_name, "mandatory": is_mandatory, "team": team.value},
            project,
        )
        self._task_generator.generate(project)
        self._session.commit()
        return item

    def set_mandatory(self, project_id: uuid.UUID, item_id: uuid.UUID, is_mandatory: bool) -> ChecklistItem:
        """Change an item between mandatory and optional. Implements FR-2.2."""
        item = self._items.in_project(project_id, item_id)
        item.set_mandatory(is_mandatory)
        self._audit.record(
            self._actor,
            AuditAction.CHECKLIST_ITEM_UPDATED,
            {"document_name": item.document_name, "mandatory": is_mandatory},
            self._projects.get(project_id),
        )
        self._session.commit()
        return item

    def collect(
        self, project_id: uuid.UUID, item_id: uuid.UUID, file_name: str | None, content: bytes | None
    ) -> ChecklistItem:
        """Tick an item off with one click, optionally attaching its validated file. Implements FR-2.4, USE-1."""
        item = self._items.in_project(project_id, item_id)
        project = self._projects.get(project_id)
        file_path = None
        if content is not None:
            # A rejected file raises FileRejectedError before anything is stored (SEC-9).
            accepted = self._validator.validate(file_name or "", content, CHECKLIST_FILE_KINDS, project)
            file_path = self._vault.save(
                project.org_id, project.project_id, VaultFolder.DRAFTS, accepted.file_name, accepted.content
            )
        item.mark_collected(self._actor.user_id, self._clock.now(), file_path)
        self._audit.record(
            self._actor,
            AuditAction.CHECKLIST_ITEM_COLLECTED,
            {"document_name": item.document_name, "file": file_path.rsplit("/", 1)[-1] if file_path else None},
            project,
        )
        self._session.commit()
        return item
