"""Requirement entity (Figure 3.23, Table 3.9)."""

import uuid
from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.errors import ConflictError, ValidationFailedError
from app.domain.base import Base
from app.domain.constraint import Constraint
from app.domain.constraint_parser import ConstraintParser
from app.domain.enum_column import EnumColumn
from app.domain.requirement_kind import RequirementKind
from app.domain.requirement_status import RequirementStatus

REQ_CODE_PREFIX = "REQ-"


class Requirement(Base):
    """An RFP requirement with a project-unique ID in the registry.

    Life cycle of Figure 3.50: Proposed -> Accepted | Merged | Rejected; edits
    are allowed while Proposed. Implements FR-1.10, FR-3.3.
    """

    __tablename__ = "requirements"
    __table_args__ = (
        UniqueConstraint("project_id", "req_code", name="uq_requirements_project_req_code"),
        CheckConstraint("kind IN ('numeric', 'boolean', 'descriptive')", name="kind"),
    )

    requirement_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("projects.project_id"), nullable=False, index=True)
    section_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("rfp_sections.section_id"))
    req_code: Mapped[str] = mapped_column(String(12), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    kind: Mapped[str] = mapped_column(String(12), nullable=False, default=RequirementKind.DESCRIPTIVE)
    status: Mapped[RequirementStatus] = mapped_column(
        EnumColumn.of(RequirementStatus, "req_status_enum"), nullable=False, default=RequirementStatus.PROPOSED
    )
    is_vague: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    duplicate_of: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("requirements.requirement_id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    constraint: Mapped[Constraint | None] = relationship(cascade="all, delete-orphan", uselist=False, lazy="selectin")

    @staticmethod
    def code_for(number: int) -> str:
        """Visible ID of the n-th requirement of a project, e.g. REQ-005. Implements FR-1.10."""
        return f"{REQ_CODE_PREFIX}{number:03d}"

    @staticmethod
    def number_of(req_code: str) -> int:
        """Inverse of `code_for`."""
        return int(req_code.removeprefix(REQ_CODE_PREFIX))

    def to_constraint(self, parser: ConstraintParser) -> Constraint | None:
        """Parse the text into a constraint and set the kind accordingly. Implements FR-3.3 (D7)."""
        constraint = parser.parse(self.text)
        self.constraint = constraint
        if constraint is None:
            self.kind = RequirementKind.DESCRIPTIVE
        else:
            self.kind = RequirementKind.BOOLEAN if constraint.is_boolean else RequirementKind.NUMERIC
        return constraint

    def accept(self) -> None:
        """Accept a proposed requirement into the registry. Implements FR-1.10."""
        self._require_proposed()
        self.status = RequirementStatus.ACCEPTED

    def edit(self, text: str, parser: ConstraintParser) -> None:
        """Replace the text of a proposed requirement and re-derive its constraint. Implements FR-1.10."""
        self._require_proposed()
        cleaned = text.strip()
        if not cleaned:
            raise ValidationFailedError("Requirement text must not be empty.")
        self.text = cleaned
        self.to_constraint(parser)

    def merge_into(self, target: "Requirement") -> None:
        """Mark this proposed requirement as merged into `target`. Implements FR-1.10."""
        self._require_proposed()
        if target.requirement_id == self.requirement_id or target.project_id != self.project_id:
            raise ValidationFailedError(
                "A requirement can only be merged into another requirement of the same project."
            )
        if target.status in (RequirementStatus.MERGED, RequirementStatus.REJECTED):
            raise ConflictError("The merge target must be proposed or accepted.")
        self.status = RequirementStatus.MERGED
        self.duplicate_of = target.requirement_id

    def reject(self) -> None:
        """Reject a proposed requirement. Implements FR-1.10."""
        self._require_proposed()
        self.status = RequirementStatus.REJECTED

    def _require_proposed(self) -> None:
        if self.status is not RequirementStatus.PROPOSED:
            raise ConflictError(
                f"{self.req_code} is already {self.status.value}; only proposed requirements can change."
            )
