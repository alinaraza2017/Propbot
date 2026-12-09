"""Project entity (Figure 3.23, table projects)."""

import uuid
from datetime import datetime
from types import MappingProxyType
from typing import Final

from sqlalchemy import DateTime, ForeignKey, Index, String, func
from sqlalchemy.dialects.postgresql import TSVECTOR, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.errors import ConflictError
from app.domain.base import Base
from app.domain.enum_column import EnumColumn
from app.domain.project_status import ProjectStatus

_ALLOWED_TRANSITIONS: Final = MappingProxyType(
    {
        ProjectStatus.ACTIVE: frozenset({ProjectStatus.SUBMITTED}),
        ProjectStatus.SUBMITTED: frozenset({ProjectStatus.WON, ProjectStatus.LOST}),
        ProjectStatus.WON: frozenset(),
        ProjectStatus.LOST: frozenset(),
    }
)


class Project(Base):
    """One bid for one RFP; owns its outputs and its vault folders.

    Implements FR-9.1, FR-9.3, FR-9.6, FR-1.9 (Figure 3.48).
    """

    __tablename__ = "projects"
    __table_args__ = (Index("ix_projects_search_vector", "search_vector", postgresql_using="gin"),)

    project_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    org_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organisations.org_id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    telecom_client: Mapped[str] = mapped_column(String(120), nullable=False)
    status: Mapped[ProjectStatus] = mapped_column(
        EnumColumn.of(ProjectStatus, "status_enum"), nullable=False, default=ProjectStatus.ACTIVE
    )
    closing_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    search_vector: Mapped[str | None] = mapped_column(TSVECTOR)

    def set_status(self, status: ProjectStatus) -> ProjectStatus:
        """Move the project along Figure 3.48 and return the previous status. Implements FR-9.6."""
        if status not in _ALLOWED_TRANSITIONS[self.status]:
            raise ConflictError(f"A project cannot move from {self.status.value} to {status.value}.")
        previous = self.status
        self.status = status
        return previous

    def set_closing_date(self, closing_date: datetime) -> None:
        """Store the bid closing date entered or confirmed by the engineer. Implements FR-1.9."""
        self.closing_date = closing_date
