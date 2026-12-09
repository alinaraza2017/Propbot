"""ComplianceRow entity (Figure 3.23, Table 3.10)."""

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.errors import ValidationFailedError
from app.domain.base import Base
from app.domain.constraint import Constraint
from app.domain.evidence_thresholds import EvidenceThresholds
from app.domain.rating import Rating
from app.domain.specification import Specification
from app.domain.unit_table import UnitTable


class ComplianceRow(Base):
    """One requirement rated for one model, with reason and evidence.

    Implements FR-3.3, FR-3.5, FR-3.6, FR-3.9, FR-3.10.
    """

    __tablename__ = "compliance_rows"
    __table_args__ = (
        CheckConstraint("rating IN ('FC', 'PC', 'NC')", name="rating"),
        CheckConstraint("match_score IS NULL OR (match_score >= 0 AND match_score <= 1)", name="match_score"),
        CheckConstraint("overridden_by IS NULL OR justification IS NOT NULL", name="justification"),
    )

    row_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    matrix_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("compliance_matrices.matrix_id"), nullable=False, index=True
    )
    requirement_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("requirements.requirement_id"), nullable=False)
    model_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("proposed_models.model_id"), nullable=False)
    rating: Mapped[str] = mapped_column(String(2), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    evidence: Mapped[str | None] = mapped_column(Text)
    match_score: Mapped[Decimal | None] = mapped_column(Numeric(4, 3))
    needs_review: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    justification: Mapped[str | None] = mapped_column(Text)
    overridden_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.user_id"))
    overridden_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    @property
    def is_disqualification_risk(self) -> bool:
        """NC rows carry the red disqualification-risk label. Implements FR-3.5."""
        return self.rating == Rating.NC

    def rate_by_rule(
        self, constraint: Constraint, specification: Specification, unit_table: UnitTable, tolerance: float
    ) -> None:
        """Rate a numeric or boolean requirement by its constraint (Figure 3.31). Implements FR-3.3, FR-3.10."""
        outcome = constraint.evaluate(specification, unit_table, tolerance)
        self.rating = outcome.rating.value
        self.reason = outcome.reason
        self.evidence = outcome.evidence
        self.match_score = None
        self.needs_review = False

    def rate_by_evidence(self, passage: str | None, score: float | None, thresholds: EvidenceThresholds) -> None:
        """Rate a descriptive requirement from its top-ranked passage (Figure 3.31). Implements FR-3.9, FR-3.10."""
        if passage is None or score is None:
            self.rating = Rating.NC.value
            self.reason = "No datasheet passage was found for this requirement."
            self.evidence = None
            self.match_score = None
            self.needs_review = True
            return
        rating = (
            Rating.FC
            if score >= thresholds.fully_compliant
            else Rating.PC
            if score >= thresholds.partially_compliant
            else Rating.NC
        )
        self.rating = rating.value
        self.reason = f"Descriptive match: the top-ranked datasheet passage scored {score:.2f}."
        self.evidence = passage
        self.match_score = Decimal(f"{score:.3f}")
        self.needs_review = score < thresholds.needs_review

    def override(self, rating: Rating, justification: str, user_id: uuid.UUID, now: datetime) -> str:
        """Replace the rating with the engineer's; the justification is mandatory. Implements FR-3.6.

        Returns the previous rating for the audit record.
        """
        note = justification.strip()
        if not note:
            raise ValidationFailedError("A justification note is required to override a rating.")
        previous = self.rating
        self.rating = rating.value
        self.justification = note
        self.overridden_by = user_id
        self.overridden_at = now
        return previous

    @property
    def is_overridden(self) -> bool:
        """True when the engineer replaced the computed rating (FR-3.6)."""
        return self.overridden_by is not None

    def keep_override(self, previous: "ComplianceRow") -> None:
        """Carry an engineer's override of the same requirement and model into a new run. Implements FR-3.6."""
        if previous.is_overridden:
            self.rating = previous.rating
            self.justification = previous.justification
            self.overridden_by = previous.overridden_by
            self.overridden_at = previous.overridden_at
