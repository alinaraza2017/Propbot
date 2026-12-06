"""Background RFP parsing in two stages (Figure 3.27, Figure 3.49)."""

import logging
import time
import uuid
from collections.abc import Sequence

from sqlalchemy.orm import Session

from app.ai.rfp_analysis_pipeline import RfpAnalysisPipeline
from app.ai.stage_one_result import StageOneResult
from app.ai.stage_two_result import StageTwoResult
from app.core.clock import Clock
from app.core.errors import PropBotError
from app.domain.audit_action import AuditAction
from app.domain.constraint_parser import ConstraintParser
from app.domain.extracted_entity import ExtractedEntity
from app.domain.project import Project
from app.domain.requirement import Requirement
from app.domain.rfp_document import GENERIC_CLIENT_FORMAT, RFPDocument
from app.domain.rfp_section import RFPSection
from app.domain.user import User
from app.infrastructure.database import Database
from app.infrastructure.file_vault import FileVault
from app.infrastructure.repositories.parse_recovery_repository import ParseRecoveryRepository
from app.infrastructure.repositories.project_repository import ProjectRepository
from app.infrastructure.repositories.requirement_repository import RequirementRepository
from app.infrastructure.repositories.rfp_document_repository import RfpDocumentRepository
from app.security.file_kind import FileKind
from app.services.audit_service import AuditService

_LOGGER = logging.getLogger("propbot.parsing")
_INTERNAL_FAILURE = "Parsing failed because of an internal error. Please retry."
_INTERRUPTED = "Parsing was interrupted by a server restart. Please retry."


class RfpParsingService:
    """Runs the AI pipeline on an uploaded RFP outside the request (FR-1.7).

    Stage 1 stores the classified sections and commits, so the engineer sees
    them early (Parsing -> Classified). Stage 2 stores entities, requirements
    (REQ-001...), delivery scope and closing-date candidates in one transaction
    (Classified -> Extracted). Any error marks the document Failed with a
    readable reason (Figure 3.49). Implements FR-1.2-FR-1.7, FR-1.9, FR-1.10, REL-6.
    """

    def __init__(
        self,
        database: Database,
        pipeline: RfpAnalysisPipeline,
        vault: FileVault,
        constraint_parser: ConstraintParser,
        clock: Clock,
    ) -> None:
        """Keep the session factory and the collaborators of the pipeline run."""
        self._database = database
        self._pipeline = pipeline
        self._vault = vault
        self._constraint_parser = constraint_parser
        self._clock = clock

    def parse(self, document_id: uuid.UUID, org_id: uuid.UUID, actor_id: uuid.UUID) -> None:
        """Parse a document that is in the Parsing state. Implements FR-1.7."""
        started = time.perf_counter()
        with self._database.session() as session:
            try:
                self._run(session, document_id, org_id, actor_id, started)
            except Exception as error:  # noqa: BLE001 - every failure must end in the Failed state (REL-6)
                session.rollback()
                reason = error.detail if isinstance(error, PropBotError) else _INTERNAL_FAILURE
                _LOGGER.exception("rfp parsing failed", extra={"document_id": str(document_id)})
                self._fail(session, document_id, org_id, actor_id, reason)

    def recover_interrupted(self) -> None:
        """At start-up, mark parses cut off by a restart as Failed so they can be retried. Implements REL-6."""
        with self._database.session() as session:
            count = ParseRecoveryRepository(session).fail_interrupted(_INTERRUPTED)
            session.commit()
        if count:
            _LOGGER.warning("interrupted parses marked failed", extra={"document_count": count})

    def _run(
        self, session: Session, document_id: uuid.UUID, org_id: uuid.UUID, actor_id: uuid.UUID, started: float
    ) -> None:
        document = RfpDocumentRepository(session, org_id).get(document_id)
        content = self._vault.read(org_id, document.file_path)
        stage_one = self._pipeline.classify_document(content, FileKind(document.file_type))
        sections = self._store_sections(session, document, stage_one)
        session.commit()
        classified_seconds = time.perf_counter() - started
        stage_two = self._pipeline.extract_details(
            stage_one.sections, [section.category for section in sections], stage_one.document.full_text
        )
        project = session.get(Project, document.project_id)
        first_number = RequirementRepository(session, org_id).last_number(document.project_id)
        requirement_count = self._store_details(session, document, sections, stage_two, first_number)
        ProjectRepository(session, org_id).refresh_search_vector(project.project_id)
        details = {
            "result": "extracted",
            "client_format": document.client_format,
            "section_count": len(sections),
            "requirement_count": requirement_count,
            "delivery_scope": document.delivery_scope,
            "classified_seconds": round(classified_seconds, 1),
            "extracted_seconds": round(time.perf_counter() - started, 1),
        }
        AuditService(session).record(session.get(User, actor_id), AuditAction.RFP_PARSING, details, project)
        session.commit()
        _LOGGER.info("rfp parsed", extra={"document_id": str(document_id), **details})

    def _store_sections(self, session: Session, document: RFPDocument, result: StageOneResult) -> list[RFPSection]:
        sections = [
            RFPSection(
                section_id=uuid.uuid4(),
                document_id=document.document_id,
                position=split.position,
                heading=split.heading[:500],
                text=split.text,
                category=classification.category,
                confidence=classification.confidence,
            )
            for split, classification in zip(result.sections, result.classifications, strict=True)
        ]
        session.add_all(sections)
        client_format = result.client_format.name if result.client_format else GENERIC_CLIENT_FORMAT
        document.mark_classified(client_format, result.document.page_count, self._clock.now())
        return sections

    def _store_details(
        self,
        session: Session,
        document: RFPDocument,
        sections: Sequence[RFPSection],
        result: StageTwoResult,
        first_number: int,
    ) -> int:
        section_by_position = {section.position: section for section in sections}
        session.add_all(
            ExtractedEntity(
                section_id=section_by_position[position].section_id,
                entity_type=found.entity_type.value,
                value=found.value,
                quantity=found.quantity,
            )
            for position, entities in result.entities.items()
            for found in entities
        )
        for offset, found in enumerate(result.requirements, start=1):
            requirement = Requirement(
                requirement_id=uuid.uuid4(),
                project_id=document.project_id,
                section_id=section_by_position[found.section_position].section_id,
                req_code=Requirement.code_for(first_number + offset),
                text=found.text,
            )
            requirement.to_constraint(self._constraint_parser)
            session.add(requirement)
        document.mark_extracted(
            result.delivery_scope,
            [candidate.to_record() for candidate in result.closing_dates],
            self._clock.now(),
        )
        session.flush()
        return len(result.requirements)

    def _fail(
        self, session: Session, document_id: uuid.UUID, org_id: uuid.UUID, actor_id: uuid.UUID, reason: str
    ) -> None:
        document = RfpDocumentRepository(session, org_id).get(document_id)
        document.mark_failed(reason)
        project = session.get(Project, document.project_id)
        AuditService(session).record(
            session.get(User, actor_id), AuditAction.RFP_PARSING, {"result": "failed", "reason": reason}, project
        )
        session.commit()
