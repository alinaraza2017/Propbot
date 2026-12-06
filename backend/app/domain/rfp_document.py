"""RFPDocument entity (Figure 3.23, table rfp_documents)."""

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.errors import ConflictError
from app.domain.base import Base
from app.domain.parse_status import ParseStatus

GENERIC_CLIENT_FORMAT = "generic"


class RFPDocument(Base):
    """An uploaded RFP file and the state and results of its parsing.

    Implements FR-1.1, FR-1.5, FR-1.6, FR-1.7, FR-1.9 (Figure 3.49).
    """

    __tablename__ = "rfp_documents"

    document_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("projects.project_id"), nullable=False, index=True)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_type: Mapped[str] = mapped_column(String(10), nullable=False)
    size_mb: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False)
    file_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    page_count: Mapped[int | None] = mapped_column(Integer)
    client_format: Mapped[str | None] = mapped_column(String(40))
    delivery_scope: Mapped[list[str] | None] = mapped_column(ARRAY(String(20)))
    parse_status: Mapped[str] = mapped_column(String(12), nullable=False, default=ParseStatus.UPLOADED)
    parse_error: Mapped[str | None] = mapped_column(Text)
    closing_date_candidates: Mapped[list[dict[str, str]] | None] = mapped_column(JSONB)
    uploaded_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.user_id"), nullable=False)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    classified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    extracted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    @property
    def is_client_format_recognised(self) -> bool:
        """False when generic parsing rules were applied (FR-1.6 notice)."""
        return self.client_format not in (None, GENERIC_CLIENT_FORMAT)

    def start_parsing(self) -> None:
        """Enter the Parsing state; also the 'engineer retries' transition from Failed (Figure 3.49)."""
        if self.parse_status not in (ParseStatus.UPLOADED, ParseStatus.FAILED):
            raise ConflictError("Parsing can only start for a new or failed upload.")
        self.parse_status = ParseStatus.PARSING
        self.parse_error = None

    def mark_classified(self, client_format: str, page_count: int, now: datetime) -> None:
        """Record stage 1 results: sections are shown from now on. Implements FR-1.6, FR-1.7."""
        self.client_format = client_format
        self.page_count = page_count
        self.parse_status = ParseStatus.CLASSIFIED
        self.classified_at = now

    def mark_extracted(
        self, delivery_scope: list[str], closing_date_candidates: list[dict[str, str]], now: datetime
    ) -> None:
        """Record stage 2 results; each candidate holds `value` (ISO date-time) and `source` text.

        Implements FR-1.5, FR-1.7, FR-1.9.
        """
        self.delivery_scope = delivery_scope
        self.closing_date_candidates = closing_date_candidates
        self.parse_status = ParseStatus.EXTRACTED
        self.extracted_at = now

    def mark_failed(self, reason: str) -> None:
        """Enter the Failed state with a reason the engineer can read (Figure 3.49, REL-5)."""
        self.parse_status = ParseStatus.FAILED
        self.parse_error = reason
