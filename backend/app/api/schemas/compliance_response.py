"""The compliance matrix of a project (W-13, W-14)."""

from datetime import datetime

from pydantic import BaseModel

from app.api.schemas.compliance_model_response import ComplianceModelResponse
from app.api.schemas.compliance_requirement_response import ComplianceRequirementResponse
from app.domain.compliance_report import ComplianceReport


class ComplianceResponse(BaseModel):
    """Models, rated requirements, generation time, equipment categories and the inputs needed to run.

    Implements FR-3.1, FR-3.4, FR-3.5, FR-3.8, FR-3.10.
    """

    models: list[ComplianceModelResponse]
    requirements: list[ComplianceRequirementResponse]
    generated_at: datetime | None
    equipment_categories: list[str]
    accepted_requirement_count: int
    max_models: int

    @classmethod
    def of(cls, report: ComplianceReport, max_models: int) -> "ComplianceResponse":
        """Build the response from the report."""
        return cls(
            models=[ComplianceModelResponse.of(model, report) for model in report.models],
            requirements=[ComplianceRequirementResponse.of(requirement, report) for requirement in report.requirements],
            generated_at=report.generated_at,
            equipment_categories=report.equipment_categories,
            accepted_requirement_count=report.accepted_requirement_count,
            max_models=max_models,
        )
