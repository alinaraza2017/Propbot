"""One requirement row of the matrix with a cell per model (W-14)."""

import uuid

from pydantic import BaseModel

from app.api.schemas.compliance_cell_response import ComplianceCellResponse
from app.domain.compliance_report import ComplianceReport
from app.domain.requirement import Requirement
from app.domain.requirement_kind import RequirementKind


class ComplianceRequirementResponse(BaseModel):
    """Requirement ID, text, kind, its constraint in words and the model cells. Implements FR-3.3, FR-3.8."""

    requirement_id: uuid.UUID
    req_code: str
    text: str
    kind: RequirementKind
    target: str | None
    cells: list[ComplianceCellResponse]

    @classmethod
    def of(cls, requirement: Requirement, report: ComplianceReport) -> "ComplianceRequirementResponse":
        """Build the row with one cell per compared model, in model order."""
        cells = [report.cell(requirement.requirement_id, model.model_id) for model in report.models]
        return cls(
            requirement_id=requirement.requirement_id,
            req_code=requirement.req_code,
            text=requirement.text,
            kind=RequirementKind(requirement.kind),
            target=requirement.constraint.describe() if requirement.constraint else None,
            cells=[ComplianceCellResponse.of(cell) for cell in cells if cell is not None],
        )
