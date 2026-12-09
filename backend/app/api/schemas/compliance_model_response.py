"""One compared model with its specification and score (W-13, W-14)."""

import uuid
from pathlib import PurePosixPath

from pydantic import BaseModel

from app.api.schemas.specification_parameter_response import SpecificationParameterResponse
from app.domain.compliance_report import ComplianceReport
from app.domain.proposed_model import ProposedModel
from app.domain.rating import Rating
from app.domain.spec_source import SpecSource


class ComplianceModelResponse(BaseModel):
    """Vendor, model, category, specification source and parameters, percentage and counts.

    Implements FR-3.1, FR-3.2, FR-3.4, FR-3.5, FR-3.8.
    """

    model_id: uuid.UUID
    vendor: str
    model_number: str
    category: str
    spec_source: SpecSource
    spec_confirmed: bool
    datasheet_name: str | None
    parameters: list[SpecificationParameterResponse]
    percentage: float | None
    nc_count: int
    needs_review_count: int

    @classmethod
    def of(cls, model: ProposedModel, report: ComplianceReport) -> "ComplianceModelResponse":
        """Build the response; the datasheet is named by its file name in /Drafts."""
        return cls(
            model_id=model.model_id,
            vendor=model.vendor,
            model_number=model.model_number,
            category=model.category,
            spec_source=SpecSource(model.spec_source),
            spec_confirmed=model.spec_confirmed,
            datasheet_name=PurePosixPath(model.datasheet_path).name if model.datasheet_path else None,
            parameters=[SpecificationParameterResponse.of(key, entry) for key, entry in model.spec_parameters.items()],
            percentage=report.percentage(model.model_id),
            nc_count=report.count(model.model_id, Rating.NC),
            needs_review_count=report.needs_review_count(model.model_id),
        )
