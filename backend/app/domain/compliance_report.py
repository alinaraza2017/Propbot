"""Read model of a project's compliance matrix (W-14, FR-3.7)."""

import uuid
from dataclasses import dataclass
from datetime import datetime

from app.domain.compliance_matrix import ComplianceMatrix
from app.domain.compliance_row import ComplianceRow
from app.domain.proposed_model import ProposedModel
from app.domain.rating import Rating
from app.domain.requirement import Requirement


@dataclass(frozen=True)
class ComplianceReport:
    """The compared models, the rated requirements and their rows, as shown on W-14 and exported to .xlsx.

    Implements FR-3.4, FR-3.5, FR-3.7, FR-3.8.
    """

    project_name: str
    generated_at: datetime | None
    models: list[ProposedModel]
    requirements: list[Requirement]
    rows: list[ComplianceRow]
    equipment_categories: list[str]
    accepted_requirement_count: int

    def cell(self, requirement_id: uuid.UUID, model_id: uuid.UUID) -> ComplianceRow | None:
        """The row rating one requirement for one model, if the matrix has it."""
        return next(
            (row for row in self.rows if row.requirement_id == requirement_id and row.model_id == model_id), None
        )

    def percentage(self, model_id: uuid.UUID) -> float | None:
        """Overall compliance percentage of one model. Implements FR-3.4."""
        return ComplianceMatrix.percentage(self.rows, model_id)

    def count(self, model_id: uuid.UUID, rating: Rating) -> int:
        """Number of the model's rows with `rating` (NC rows are disqualification risks, FR-3.5)."""
        return sum(1 for row in self.rows if row.model_id == model_id and row.rating == rating)

    def needs_review_count(self, model_id: uuid.UUID) -> int:
        """Number of the model's low-confidence rows (FR-3.10)."""
        return sum(1 for row in self.rows if row.model_id == model_id and row.needs_review)
