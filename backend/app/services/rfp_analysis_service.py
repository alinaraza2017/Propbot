"""RFP analysis review: sections, closing date, requirement registry and retry (W-06-W-10)."""

import uuid
from collections.abc import Callable
from datetime import datetime
from types import MappingProxyType
from typing import Final

from sqlalchemy.orm import Session

from app.core.errors import ValidationFailedError
from app.core.local_time import LocalTime
from app.domain.audit_action import AuditAction
from app.domain.constraint_parser import ConstraintParser
from app.domain.extracted_entity import ExtractedEntity
from app.domain.project import Project
from app.domain.requirement import Requirement
from app.domain.requirement_status import RequirementStatus
from app.domain.rfp_document import RFPDocument
from app.domain.rfp_section import RFPSection
from app.domain.section_category import SectionCategory
from app.domain.user import User
from app.infrastructure.repositories.project_repository import ProjectRepository
from app.infrastructure.repositories.requirement_repository import RequirementRepository
from app.infrastructure.repositories.rfp_document_repository import RfpDocumentRepository
from app.infrastructure.repositories.rfp_section_repository import RfpSectionRepository
from app.services.audit_service import AuditService
from app.services.bid_task_generator import BidTaskGenerator

_DECISIONS: Final[MappingProxyType[RequirementStatus, Callable[[Requirement], None]]] = MappingProxyType(
    {RequirementStatus.ACCEPTED: Requirement.accept, RequirementStatus.REJECTED: Requirement.reject}
)


class RfpAnalysisService:
    """Shows parsing results and applies the engineer's corrections, each one audited.

    Implements FR-1.6, FR-1.7, FR-1.8, FR-1.9, FR-1.10, FR-15.1, FR-17.1.
    """

    def __init__(
        self,
        session: Session,
        actor: User,
        constraint_parser: ConstraintParser,
        local_time: LocalTime,
        task_generator: BidTaskGenerator,
    ) -> None:
        """Bind the service to the request's session, the signed-in user, the constraint parser, the
        time zone in which engineers enter dates and the bid task generator."""
        self._session = session
        self._local_time = local_time
        self._task_generator = task_generator
        self._actor = actor
        self._constraint_parser = constraint_parser
        self._projects = ProjectRepository(session, actor.org_id)
        self._documents = RfpDocumentRepository(session, actor.org_id)
        self._sections = RfpSectionRepository(session, actor.org_id)
        self._requirements = RequirementRepository(session, actor.org_id)
        self._audit = AuditService(session)

    def document(self, project_id: uuid.UUID) -> RFPDocument:
        """The project's RFP with its parsing state (polled for progress, USE-4). Implements FR-1.7."""
        return self._documents.latest_for_project(project_id)

    def sections(self, project_id: uuid.UUID) -> tuple[list[RFPSection], list[ExtractedEntity]]:
        """Classified sections in reading order and the entities found in them. Implements FR-1.3, FR-1.4."""
        document = self._documents.latest_for_project(project_id)
        return (
            self._sections.for_document(document.document_id),
            self._sections.entities_for_document(document.document_id),
        )

    def relabel(self, project_id: uuid.UUID, section_id: uuid.UUID, category: SectionCategory) -> RFPSection:
        """Correct the category of a section (W-07). Implements FR-1.8."""
        document = self._documents.latest_for_project(project_id)
        section = self._sections.get(section_id)
        if section.document_id != document.document_id:
            raise ValidationFailedError("The section does not belong to this project's RFP.")
        previous = section.relabel(category)
        self._audit.record(
            self._actor,
            AuditAction.SECTION_RELABEL,
            {"section": section.heading[:120], "from": previous.value, "to": category.value},
            self._project(project_id),
        )
        self._session.commit()
        return section

    def set_closing_date(self, project_id: uuid.UUID, closing_date: datetime) -> Project:
        """Store the closing date confirmed or entered by the engineer (W-08) and generate the bid tasks
        that were waiting for it. Implements FR-1.9, FR-17.1."""
        # Dates typed on W-08 are local tender times (e.g. PKT), not UTC.
        closing_date = self._local_time.aware(closing_date)
        project = self._project(project_id)
        project.set_closing_date(closing_date)
        self._audit.record(
            self._actor, AuditAction.CLOSING_DATE_SET, {"closing_date": closing_date.isoformat()}, project
        )
        self._task_generator.generate(project)
        self._session.commit()
        return project

    def requirements(self, project_id: uuid.UUID) -> list[tuple[Requirement, SectionCategory | None]]:
        """The project's requirement registry with the category of each source section. Implements FR-1.10."""
        return self._requirements.for_project(self._project(project_id).project_id)

    def decide(self, project_id: uuid.UUID, requirement_id: uuid.UUID, status: RequirementStatus) -> Requirement:
        """Accept or reject a proposed requirement. Implements FR-1.10."""
        decision = _DECISIONS.get(status)
        if decision is None:
            raise ValidationFailedError("A requirement can only be accepted or rejected here.")
        requirement = self._requirements.in_project(project_id, requirement_id)
        decision(requirement)
        self._record_decision(project_id, requirement, status.value)
        self._session.commit()
        return requirement

    def edit(self, project_id: uuid.UUID, requirement_id: uuid.UUID, text: str) -> Requirement:
        """Change the text of a proposed requirement; its constraint is parsed again. Implements FR-1.10."""
        requirement = self._requirements.in_project(project_id, requirement_id)
        requirement.edit(text, self._constraint_parser)
        self._record_decision(project_id, requirement, "edited")
        self._session.commit()
        return requirement

    def merge(self, project_id: uuid.UUID, requirement_ids: list[uuid.UUID]) -> list[Requirement]:
        """Merge the selected requirements into the one with the lowest ID. Implements FR-1.10."""
        selected = sorted(
            {self._requirements.in_project(project_id, requirement_id) for requirement_id in requirement_ids},
            key=lambda requirement: Requirement.number_of(requirement.req_code),
        )
        if len(selected) < 2:
            raise ValidationFailedError("Select at least two requirements to merge.")
        target, *duplicates = selected
        for duplicate in duplicates:
            duplicate.merge_into(target)
            self._record_decision(project_id, duplicate, "merged", merged_into=target.req_code)
        self._session.commit()
        return selected

    def retry(self, project_id: uuid.UUID) -> RFPDocument:
        """Restart parsing of a failed RFP from the beginning (Figure 3.49, REL-5). Implements FR-1.7."""
        document = self._documents.latest_for_project(project_id)
        document.start_parsing()
        self._sections.delete_for_document(document.document_id)
        self._session.commit()
        return document

    def _record_decision(self, project_id: uuid.UUID, requirement: Requirement, decision: str, **extra: str) -> None:
        self._audit.record(
            self._actor,
            AuditAction.REQUIREMENT_DECISION,
            {"req_code": requirement.req_code, "decision": decision, **extra},
            self._project(project_id),
        )

    def _project(self, project_id: uuid.UUID) -> Project:
        return self._projects.get(project_id)
