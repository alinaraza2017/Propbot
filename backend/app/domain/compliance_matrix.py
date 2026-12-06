"""ComplianceMatrix entity (Figure 3.23, table compliance_matrices)."""

import uuid
from collections.abc import Iterable
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.base import Base
from app.domain.compliance_row import ComplianceRow
from app.domain.rating import Rating

PC_WEIGHT = 0.5


class ComplianceMatrix(Base):
    """The compliance rows of a project for up to three models. Implements FR-3.4, FR-3.8."""

    __tablename__ = "compliance_matrices"

    matrix_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("projects.project_id"), nullable=False, unique=True)
    created_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.user_id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    @staticmethod
    def percentage(rows: Iterable[ComplianceRow], model_id: uuid.UUID) -> float | None:
        """(FC + 0.5 x PC) / rows of the model x 100; None before any row exists. Implements FR-3.4."""
        ratings = [row.rating for row in rows if row.model_id == model_id]
        if not ratings:
            return None
        score = ratings.count(Rating.FC) + PC_WEIGHT * ratings.count(Rating.PC)
        return round(score / len(ratings) * 100, 1)
