"""RFPSection entity (Figure 3.23, table rfp_sections)."""

import uuid

from sqlalchemy import Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.base import Base
from app.domain.enum_column import EnumColumn
from app.domain.section_category import SectionCategory


class RFPSection(Base):
    """One section of an RFP with its category. Implements FR-1.3, FR-1.8."""

    __tablename__ = "rfp_sections"

    section_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    document_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("rfp_documents.document_id"), nullable=False, index=True)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    heading: Mapped[str] = mapped_column(String(500), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[SectionCategory] = mapped_column(EnumColumn.of(SectionCategory, "category_enum"), nullable=False)
    confidence: Mapped[float | None] = mapped_column(Float)

    def relabel(self, category: SectionCategory) -> SectionCategory:
        """Apply the engineer's correction and return the previous category. Implements FR-1.8."""
        previous = self.category
        self.category = category
        return previous
