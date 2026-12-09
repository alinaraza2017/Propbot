"""Builds the compliance read model of a project (W-13, W-14)."""

from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.domain.compliance_report import ComplianceReport
from app.domain.entity_type import EntityType
from app.domain.project import Project
from app.domain.requirement_status import RequirementStatus
from app.infrastructure.repositories.compliance_matrix_repository import ComplianceMatrixRepository
from app.infrastructure.repositories.compliance_row_repository import ComplianceRowRepository
from app.infrastructure.repositories.requirement_repository import RequirementRepository
from app.infrastructure.repositories.rfp_document_repository import RfpDocumentRepository
from app.infrastructure.repositories.rfp_section_repository import RfpSectionRepository


class ComplianceReportBuilder:
    """Collects models, rated requirements, rows and the equipment categories of the RFP.

    Implements FR-3.1, FR-3.4, FR-3.8, FR-12.2.
    """

    def __init__(self, session: Session) -> None:
        """Bind the builder to the request's session."""
        self._session = session

    def build(self, project: Project) -> ComplianceReport:
        """The project's current compliance matrix (empty before the first model is added)."""
        org_id = project.org_id
        matrix = ComplianceMatrixRepository(self._session, org_id).for_project(project.project_id)
        rows = ComplianceRowRepository(self._session, org_id).for_matrix(matrix.matrix_id) if matrix else []
        models = ComplianceMatrixRepository(self._session, org_id).models(matrix.matrix_id) if matrix else []
        registry = [
            requirement
            for requirement, _ in RequirementRepository(self._session, org_id).for_project(project.project_id)
        ]
        rated_ids = {row.requirement_id for row in rows}
        return ComplianceReport(
            project_name=project.name,
            generated_at=matrix.updated_at if matrix else None,
            models=models,
            requirements=[requirement for requirement in registry if requirement.requirement_id in rated_ids],
            rows=rows,
            equipment_categories=self._equipment_categories(project),
            accepted_requirement_count=sum(
                1 for requirement in registry if requirement.status == RequirementStatus.ACCEPTED
            ),
        )

    def _equipment_categories(self, project: Project) -> list[str]:
        """Distinct equipment names found in the RFP (FR-1.4), offered as categories on W-14 (FR-3.1)."""
        try:
            document = RfpDocumentRepository(self._session, project.org_id).latest_for_project(project.project_id)
        except NotFoundError:
            return []
        entities = RfpSectionRepository(self._session, project.org_id).entities_for_document(document.document_id)
        names: dict[str, str] = {}
        for entity in entities:
            if entity.entity_type == EntityType.EQUIPMENT:
                names.setdefault(entity.value.lower(), entity.value)
        return sorted(names.values(), key=str.lower)
