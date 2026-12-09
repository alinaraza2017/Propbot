"""ChecklistItem entity (Figure 3.23, table checklist_items)."""

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.errors import ConflictError, ValidationFailedError
from app.domain.base import Base
from app.domain.team import Team


class ChecklistItem(Base):
    """A required submission document and its collection state. Implements FR-2.1-FR-2.5, FR-2.7."""

    __tablename__ = "checklist_items"

    item_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("projects.project_id"), nullable=False, index=True)
    requirement_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("requirements.requirement_id"))
    document_name: Mapped[str] = mapped_column(String(255), nullable=False)
    is_mandatory: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    responsible_team: Mapped[str] = mapped_column(String(20), nullable=False)
    is_collected: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    is_custom: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    source_sentence: Mapped[str | None] = mapped_column(Text)
    file_path: Mapped[str | None] = mapped_column(String(1000))
    collected_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.user_id"))
    collected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    @classmethod
    def create(
        cls,
        project_id: uuid.UUID,
        document_name: str,
        is_mandatory: bool,
        team: Team,
        is_custom: bool = False,
        source_sentence: str | None = None,
    ) -> "ChecklistItem":
        """Create an outstanding item (extracted, or custom when `is_custom`). Implements FR-2.1, FR-2.7."""
        name = document_name.strip()
        if not name:
            raise ValidationFailedError("Document name must not be empty.")
        return cls(
            item_id=uuid.uuid4(),
            project_id=project_id,
            document_name=name[:255],
            is_mandatory=is_mandatory,
            responsible_team=team.value,
            is_custom=is_custom,
            is_collected=False,
            source_sentence=source_sentence,
        )

    def mark_collected(self, user_id: uuid.UUID, now: datetime, file_path: str | None = None) -> None:
        """Tick the item off, optionally with its stored file. Implements FR-2.4, USE-1."""
        if self.is_collected and file_path is None:
            raise ConflictError("The item is already collected.")
        self.is_collected = True
        self.collected_by = user_id
        self.collected_at = now
        if file_path is not None:
            self.file_path = file_path

    def set_mandatory(self, is_mandatory: bool) -> None:
        """Apply the engineer's mandatory/optional decision. Implements FR-2.2."""
        self.is_mandatory = is_mandatory
