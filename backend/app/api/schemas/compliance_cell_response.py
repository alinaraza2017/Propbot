"""Rating of one requirement for one model (W-14)."""

import uuid
from decimal import Decimal

from pydantic import BaseModel

from app.domain.compliance_row import ComplianceRow
from app.domain.rating import Rating


class ComplianceCellResponse(BaseModel):
    """Rating with reason, evidence, match score, review flag, disqualification risk and override.

    Implements FR-3.3, FR-3.5, FR-3.6, FR-3.9, FR-3.10.
    """

    row_id: uuid.UUID
    model_id: uuid.UUID
    rating: Rating
    reason: str
    evidence: str | None
    match_score: Decimal | None
    needs_review: bool
    is_disqualification_risk: bool
    is_overridden: bool
    justification: str | None

    @classmethod
    def of(cls, row: ComplianceRow) -> "ComplianceCellResponse":
        """Build the response from a stored row."""
        return cls(
            row_id=row.row_id,
            model_id=row.model_id,
            rating=Rating(row.rating),
            reason=row.reason,
            evidence=row.evidence,
            match_score=row.match_score,
            needs_review=row.needs_review,
            is_disqualification_risk=row.is_disqualification_risk,
            is_overridden=row.is_overridden,
            justification=row.justification,
        )
