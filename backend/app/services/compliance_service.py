"""Compliance matrix generation, rating and override (Figures 3.30 and 3.31)."""

import time
import uuid

from sqlalchemy.orm import Session

from app.ai.evidence_match_result import EvidenceMatchResult
from app.ai.evidence_matcher import EvidenceMatcher
from app.ai.ranked_passage import RankedPassage
from app.core.clock import Clock
from app.core.errors import ConflictError
from app.domain.ai_usage import AiUsage
from app.domain.audit_action import AuditAction
from app.domain.compliance_matrix import ComplianceMatrix
from app.domain.compliance_report import ComplianceReport
from app.domain.compliance_row import ComplianceRow
from app.domain.project import Project
from app.domain.proposed_model import ProposedModel
from app.domain.rating import Rating
from app.domain.rating_policy import RatingPolicy
from app.domain.requirement import Requirement
from app.domain.requirement_status import RequirementStatus
from app.domain.unit_table import UnitTable
from app.domain.user import User
from app.infrastructure.repositories.compliance_matrix_repository import ComplianceMatrixRepository
from app.infrastructure.repositories.compliance_row_repository import ComplianceRowRepository
from app.infrastructure.repositories.project_repository import ProjectRepository
from app.infrastructure.repositories.requirement_repository import RequirementRepository
from app.services.audit_service import AuditService
from app.services.compliance_report_builder import ComplianceReportBuilder
from app.services.model_passage_source import ModelPassageSource

COMPLIANCE_FEATURE = "compliance_matching"


class ComplianceService:
    """Rates every accepted requirement against every compared model and stores the matrix.

    run() follows Figure 3.31: numeric and boolean requirements are rated by
    their Constraint (rateByRule), descriptive ones by the top reranked
    datasheet passage (rateByEvidence). All rows are computed before anything is
    written, so a failed run keeps the last saved matrix (REL-6). The
    Notification step of Figure 3.30 is outside Phase 1.
    Implements FR-3.3-FR-3.6, FR-3.8-FR-3.10, PER-2, OPS-3, FR-15.1.
    """

    def __init__(
        self,
        session: Session,
        actor: User,
        matcher: EvidenceMatcher,
        passage_source: ModelPassageSource,
        unit_table: UnitTable,
        policy: RatingPolicy,
        clock: Clock,
    ) -> None:
        """Bind the service to the request's session, the signed-in user and its collaborators."""
        self._session = session
        self._actor = actor
        self._matcher = matcher
        self._passage_source = passage_source
        self._unit_table = unit_table
        self._policy = policy
        self._clock = clock
        self._projects = ProjectRepository(session, actor.org_id)
        self._matrices = ComplianceMatrixRepository(session, actor.org_id)
        self._rows = ComplianceRowRepository(session, actor.org_id)
        self._audit = AuditService(session)

    def report(self, project_id: uuid.UUID) -> ComplianceReport:
        """The project's compliance matrix as shown on W-13 and W-14. Implements FR-3.4, FR-3.8."""
        return ComplianceReportBuilder(self._session).build(self._projects.get(project_id))

    def run(self, project_id: uuid.UUID) -> ComplianceReport:
        """Rate the accepted requirements for each model and replace the saved rows (ComplianceMatrix.run()).

        Implements FR-3.3, FR-3.4, FR-3.8, FR-3.9, FR-3.10, REL-6.
        """
        started = time.perf_counter()
        project = self._projects.get(project_id)
        matrix = self._matrices.for_project(project_id)
        models = self._matrices.models(matrix.matrix_id) if matrix else []
        self._check_ready(models)
        requirements = self._accepted_requirements(project_id)
        descriptive = [requirement for requirement in requirements if requirement.constraint is None]
        evidence = self._match_descriptive(descriptive, models)
        query_of = {requirement.requirement_id: index for index, requirement in enumerate(descriptive)}
        rows = [
            self._rate(
                matrix.matrix_id,
                requirement,
                model,
                evidence.best_for(query_of[requirement.requirement_id], model.model_id)
                if requirement.requirement_id in query_of
                else None,
            )
            for requirement in requirements
            for model in models
        ]
        self._keep_overrides(matrix.matrix_id, rows)
        # Only now is the old matrix replaced, in the same transaction (REL-6).
        self._rows.delete_for(matrix.matrix_id)
        self._session.add_all(rows)
        matrix.updated_at = self._clock.now()
        self._record_usage(project, evidence.tokens)
        self._audit.record(
            self._actor,
            AuditAction.COMPLIANCE_MATRIX_CREATION,
            self._run_details(models, requirements, rows, started),
            project,
        )
        self._session.commit()
        return self.report(project_id)

    def override(self, project_id: uuid.UUID, row_id: uuid.UUID, rating: Rating, justification: str) -> ComplianceRow:
        """Replace a rating with the engineer's, with a mandatory justification (W-15). Implements FR-3.6."""
        project = self._projects.get(project_id)
        row = self._rows.in_project(project_id, row_id)
        previous = row.override(rating, justification, self._actor.user_id, self._clock.now())
        requirement = self._session.get(Requirement, row.requirement_id)
        model = self._session.get(ProposedModel, row.model_id)
        self._audit.record(
            self._actor,
            AuditAction.COMPLIANCE_OVERRIDE,
            {
                "requirement": requirement.req_code,
                "model": model.display_name,
                "previous_rating": previous,
                "new_rating": rating.value,
                "justification": row.justification,
            },
            project,
        )
        self._session.commit()
        return row

    @staticmethod
    def _check_ready(models: list[ProposedModel]) -> None:
        if not models:
            raise ConflictError("Add at least one proposed model before running the compliance check.")
        unconfirmed = [model.display_name for model in models if not model.spec_confirmed]
        if unconfirmed:
            raise ConflictError(
                f"Confirm the specification of {', '.join(unconfirmed)} before running the compliance check."
            )

    def _accepted_requirements(self, project_id: uuid.UUID) -> list[Requirement]:
        registry = RequirementRepository(self._session, self._actor.org_id).for_project(project_id)
        accepted = [requirement for requirement, _ in registry if requirement.status == RequirementStatus.ACCEPTED]
        if not accepted:
            raise ConflictError("Accept at least one requirement in the registry before running the compliance check.")
        return accepted

    def _match_descriptive(self, descriptive: list[Requirement], models: list[ProposedModel]) -> EvidenceMatchResult:
        if not descriptive:
            return EvidenceMatchResult()
        passages = {model.model_id: self._passage_source.passages(model) for model in models}
        return self._matcher.match([requirement.text for requirement in descriptive], passages)

    def _rate(
        self, matrix_id: uuid.UUID, requirement: Requirement, model: ProposedModel, ranked: RankedPassage | None
    ) -> ComplianceRow:
        """One row of Figure 3.31: rateByRule() for constraints, rateByEvidence() for descriptive requirements."""
        row = ComplianceRow(matrix_id=matrix_id, requirement_id=requirement.requirement_id, model_id=model.model_id)
        if requirement.constraint is not None:
            row.rate_by_rule(
                requirement.constraint, model.get_specification(), self._unit_table, self._policy.tolerance
            )
        else:
            row.rate_by_evidence(
                ranked.passage.as_evidence() if ranked else None,
                ranked.score if ranked else None,
                self._policy.thresholds,
            )
        return row

    def _keep_overrides(self, matrix_id: uuid.UUID, rows: list[ComplianceRow]) -> None:
        # An engineer's justified decision survives a re-run of the same requirement and model (FR-3.6).
        previous = {(row.requirement_id, row.model_id): row for row in self._rows.for_matrix(matrix_id)}
        for row in rows:
            earlier = previous.get((row.requirement_id, row.model_id))
            if earlier is not None:
                row.keep_override(earlier)

    def _run_details(
        self, models: list[ProposedModel], requirements: list[Requirement], rows: list[ComplianceRow], started: float
    ) -> dict[str, object]:
        return {
            "models": [model.display_name for model in models],
            "requirement_count": len(requirements),
            "percentages": {model.display_name: ComplianceMatrix.percentage(rows, model.model_id) for model in models},
            "nc_count": sum(1 for row in rows if row.rating == Rating.NC),
            "duration_seconds": round(time.perf_counter() - started, 2),
        }

    def _record_usage(self, project: Project, tokens: int) -> None:
        if tokens:
            self._session.add(
                AiUsage(
                    org_id=project.org_id,
                    project_id=project.project_id,
                    feature=COMPLIANCE_FEATURE,
                    model=self._matcher.model,
                    tokens=tokens,
                )
            )
